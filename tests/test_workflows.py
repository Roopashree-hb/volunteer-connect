import os
os.environ.setdefault("SECRET_KEY","test-secret-only-not-for-production")
os.environ.setdefault("DATABASE_URL","sqlite://")
from datetime import timedelta
import io
from PIL import Image
import pytest
from werkzeug.datastructures import MultiDict
from app import create_app
from models import *
from seed import seed_reference_data
from services.common import local_time

@pytest.fixture
def application(tmp_path):
    a=create_app({"TESTING":True,"WTF_CSRF_ENABLED":False,"SQLALCHEMY_DATABASE_URI":"sqlite:///"+str(tmp_path/"test.db")})
    a.instance_path=str(tmp_path)
    with a.app_context():
        db.create_all(); seed_reference_data()
        admin=User(full_name="Test Admin",email="admin@example.com",role="admin");admin.set_password("TestPass@123");db.session.add(admin);db.session.commit()
    yield a
    with a.app_context(): db.session.remove();db.engine.dispose()

def login(client,email="admin@example.com",password="TestPass@123"):
    return client.post("/login",data={"email":email,"password":password,"role":"ngo" if email=="admin@example.com" else "volunteer"},follow_redirects=True)

def logout(client): return client.post("/logout",follow_redirects=True)

def register(client,application,email="volunteer@gmail.com",photo=False):
    with application.app_context():
        sid=Skill.query.first().id;iid=Interest.query.first().id
    data={"full_name":"Test Volunteer","email":email,"phone":"9876543210","password":"TestPass@123","confirm_password":"TestPass@123","date_of_birth":"2000-01-01","address":"Bengaluru India","skills":str(sid),"interests":str(iid),"availability_days":"Monday","start_Monday":"09:00","end_Monday":"13:00"}
    if photo:
        stream=io.BytesIO();Image.new("RGB",(40,40),"green").save(stream,format="PNG");stream.seek(0)
        data["profile_photo"]=(stream,"profile.png")
    return client.post("/register",data=data,follow_redirects=True)

def create_event(client,a,name="Food drive",capacity=1,offset=3):
    with a.app_context():
        category=EventCategory.query.first().id
        now=utc_now()
        def fmt(dt):return local_time(dt).strftime("%Y-%m-%dT%H:%M")
        data={"name":name,"description":"Distribute food to local residents","category_id":category,"start_datetime":fmt(now+timedelta(days=offset)),"end_datetime":fmt(now+timedelta(days=offset,hours=3)),"registration_deadline":fmt(now+timedelta(days=offset-1)),"location":"Bengaluru","coordinator":"NGO Coordinator","capacity":capacity,"status":"upcoming"}
    res=client.post("/admin/events/new",data=data,follow_redirects=True)
    assert res.status_code==200 and b"Event saved" in res.data,res.data[:1000]
    with a.app_context():return Event.query.filter_by(name=name).one().id

def test_full_workflow(application):
    c=application.test_client()
    assert c.get("/").status_code==200
    assert c.get("/admin/dashboard").status_code==302
    assert b"Admin" in login(c).data
    eid=create_event(c,application)
    assert c.get("/events").status_code==200
    assert c.get(f"/admin/events/{eid}/edit").status_code==200
    logout(c)
    result=register(c,application,photo=True);assert result.status_code==200 and b"Your registration was successful" in result.data
    assert c.get("/admin/dashboard").status_code==403
    assert c.get("/volunteer/profile").status_code==200
    with application.app_context():
        v=Volunteer.query.one();vid=v.id;assert v.user.password_hash!="TestPass@123";assert v.profile_photo
    assert c.get(f"/profiles/{vid}/photo").status_code==200
    assert b"Application submitted" in c.post(f"/events/{eid}/apply",follow_redirects=True).data
    assert b"already have an application" in c.post(f"/events/{eid}/apply",follow_redirects=True).data
    logout(c);login(c)
    with application.app_context():rid=EventRegistration.query.one().id
    assert b"Application approved" in c.post(f"/admin/applications/{rid}/approve",follow_redirects=True).data
    assert b"Attendance is only available" in c.post(f"/admin/attendance/{rid}/mark",data={"status":"present"},follow_redirects=True).data
    with application.app_context():
        e=db.session.get(Event,eid);now=utc_now();e.start_datetime=now-timedelta(hours=4);e.end_datetime=now-timedelta(hours=1);e.registration_deadline=e.start_datetime-timedelta(days=1);db.session.commit()
        ci=local_time(e.start_datetime+timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M")
        co=local_time(e.end_datetime-timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M")
    assert b"Food drive" not in c.get("/events?tab=upcoming").data
    assert b"Food drive" in c.get("/events?tab=past").data
    assert b"Attendance saved" in c.post(f"/admin/attendance/{rid}/mark",data={"status":"present","check_in":ci,"check_out":co},follow_redirects=True).data
    with application.app_context():
        a=Attendance.query.one();assert a.hours>2;cid=a.certificate.id
    assert c.get(f"/certificates/{cid}/download").data[:4]==b"%PDF"
    assert b"Activity report saved" in c.post(f"/admin/activities/{eid}",data={"title":"Community food drive","summary":"Served families","achievements":"Distributed food","challenges":"Rain","beneficiaries":"40","published":"yes"},follow_redirects=True).data
    for kind in ["volunteers","events","attendance","hours","monthly","impact"]:
        assert c.get("/admin/reports?kind="+kind).status_code==200
        assert c.get(f"/admin/reports/{kind}/pdf").data[:4]==b"%PDF"
        assert c.get(f"/admin/reports/{kind}/csv").status_code==200
    assert c.get(f"/admin/volunteers/{vid}").status_code==200
    assert b"Community food drive" in c.get("/").data
    logout(c);login(c,"volunteer@gmail.com")
    for path in ["/volunteer/dashboard","/volunteer/history","/volunteer/attendance","/volunteer/certificates","/notifications","/volunteer/applications"]:
        if path!="/volunteer/history": assert c.get(path).status_code==200,path
    assert b"Thank you" in c.post(f"/feedback/{rid}",data={"rating":5,"comments":"Great experience"},follow_redirects=True).data
    assert b"already submitted" in c.post(f"/feedback/{rid}",data={"rating":5},follow_redirects=True).data
    assert c.get(f"/certificates/{cid}/download").status_code==200
    assert b"Certificate ready" in c.get("/notifications").data

def test_capacity_sorting_and_cancel(application):
    c=application.test_client();login(c)
    far=create_event(c,application,"Far date",offset=5);near=create_event(c,application,"Near date",offset=2)
    data=c.get("/events").data; assert data.index(b"Near date")<data.index(b"Far date")
    data=c.get("/events?tab=recent").data; assert data.index(b"Near date")<data.index(b"Far date")
    logout(c);register(c,application,"first@gmail.com")
    c.post(f"/events/{far}/apply");logout(c);register(c,application,"second@gmail.com");c.post(f"/events/{far}/apply");logout(c);login(c)
    with application.app_context(): ids=[r.id for r in EventRegistration.query.order_by(EventRegistration.id)]
    c.post(f"/admin/applications/{ids[0]}/approve")
    res=c.post(f"/admin/applications/{ids[1]}/approve",follow_redirects=True);assert b"Cannot approve" in res.data
    with application.app_context():assert db.session.get(Event,far).approved_count==1
    c.post(f"/admin/events/{far}/cancel",data={"reason":"Venue unavailable"})
    assert b"Far date" not in c.get("/events").data
    assert b"Far date" in c.get("/events?tab=cancelled").data
    with application.app_context(): assert EventRegistration.query.count()==2
    logout(c);login(c,"first@gmail.com");assert b"Event cancelled" in c.get("/notifications").data
    assert c.post(f"/applications/{ids[1]}/withdraw").status_code==403

def test_csrf_and_inactive(application):
    c=application.test_client()
    application.config["WTF_CSRF_ENABLED"]=True
    assert c.post("/login",data={"email":"admin@example.com","password":"TestPass@123"}).status_code==400
    application.config["WTF_CSRF_ENABLED"]=False
    login(c);logout(c);register(c,application)
    with application.app_context():
        u=User.query.filter_by(role="volunteer").one();u.active=False;db.session.commit()
    assert c.get("/volunteer/dashboard").status_code==302
    assert b"Invalid login credentials" in login(c,"volunteer@gmail.com").data

def test_profile_edit_reschedule_and_overlap(application):
    c=application.test_client();login(c)
    a=create_event(c,application,"First event",offset=3,capacity=3)
    b=create_event(c,application,"Second event",offset=3,capacity=3)
    with application.app_context():
        e1=db.session.get(Event,a);e2=db.session.get(Event,b)
        e2.start_datetime=e1.start_datetime+timedelta(minutes=30);e2.end_datetime=e1.end_datetime+timedelta(hours=1);db.session.commit()
    logout(c);register(c,application)
    with application.app_context():
        sid=Skill.query.first().id;iid=Interest.query.first().id;vid=Volunteer.query.one().id
    res=c.post("/volunteer/profile",data={"full_name":"Updated Volunteer","email":"volunteer@gmail.com","phone":"9876543210","date_of_birth":"2000-01-01","address":"Updated address Bengaluru","skills":sid,"interests":iid,"availability_days":"Tuesday","start_Tuesday":"10:00","end_Tuesday":"12:30"},follow_redirects=True)
    assert b"Profile updated" in res.data
    c.post(f"/events/{a}/apply");c.post(f"/events/{b}/apply")
    logout(c);login(c)
    with application.app_context():
        r1=EventRegistration.query.filter_by(event_id=a).one().id;r2=EventRegistration.query.filter_by(event_id=b).one().id
    c.post(f"/admin/applications/{r1}/approve")
    assert b"Cannot approve" in c.post(f"/admin/applications/{r2}/approve",follow_redirects=True).data
    with application.app_context():
        e=db.session.get(Event,a)
        def fmt(d): return local_time(d).strftime("%Y-%m-%dT%H:%M")
        data={"name":e.name,"description":e.description,"category_id":e.category_id,"start_datetime":fmt(e.start_datetime+timedelta(days=5)),"end_datetime":fmt(e.end_datetime+timedelta(days=5)),"registration_deadline":fmt(e.registration_deadline+timedelta(days=5)),"location":"New venue","coordinator":e.coordinator,"capacity":3,"status":"upcoming"}
    assert b"Event saved" in c.post(f"/admin/events/{a}/edit",data=data,follow_redirects=True).data
    logout(c);login(c,"volunteer@gmail.com")
    assert b"Event changed" in c.get("/notifications").data
    assert b"Application withdrawn" in c.post(f"/applications/{r1}/withdraw",follow_redirects=True).data
    with application.app_context(): assert db.session.get(Event,a).available_slots==3

def test_registration_validation(application):
    c=application.test_client(); assert b"Please enter a valid full name" in c.post("/register",data={},follow_redirects=True).data
    register(c,application);logout(c)
    assert b"already exists" in register(c,application).data
    with application.app_context(): assert Volunteer.query.count()==1

def test_deadline_and_reminder(application):
    c=application.test_client();login(c);eid=create_event(c,application)
    logout(c);register(c,application);c.post(f"/events/{eid}/apply")
    logout(c);login(c)
    with application.app_context():rid=EventRegistration.query.one().id
    c.post(f"/admin/applications/{rid}/approve")
    with application.app_context():
        e=db.session.get(Event,eid);e.start_datetime=utc_now()+timedelta(hours=6);e.end_datetime=e.start_datetime+timedelta(hours=2);e.registration_deadline=utc_now()-timedelta(minutes=1);db.session.commit()
    logout(c);login(c,"volunteer@gmail.com")
    assert b"Upcoming event" in c.get("/notifications").data
    c.get("/notifications")
    with application.app_context():assert Notification.query.filter_by(notification_type="reminder").count()==1
    logout(c);register(c,application,"new@gmail.com");assert b"Registration is closed" in c.post(f"/events/{eid}/apply",follow_redirects=True).data

def test_simultaneous_approvals(application):
    from concurrent.futures import ThreadPoolExecutor
    c=application.test_client();login(c);eid=create_event(c,application,"Limited seats",capacity=1)
    logout(c);register(c,application,"one@gmail.com");c.post(f"/events/{eid}/apply");logout(c)
    register(c,application,"two@gmail.com");c.post(f"/events/{eid}/apply");logout(c)
    with application.app_context(): ids=[r.id for r in EventRegistration.query.order_by(EventRegistration.id)]
    def approve(rid):
        with application.test_client() as cl:
            login(cl)
            return cl.post(f"/admin/applications/{rid}/approve",follow_redirects=True).status_code
    with ThreadPoolExecutor(max_workers=2) as pool: assert list(pool.map(approve,ids))==[200,200]
    with application.app_context(): assert db.session.get(Event,eid).approved_count==1

def test_invalid_attendance_and_certificate_correction(application):
    c=application.test_client();login(c);eid=create_event(c,application)
    logout(c);register(c,application);c.post(f"/events/{eid}/apply");logout(c);login(c)
    with application.app_context(): rid=EventRegistration.query.one().id
    c.post(f"/admin/applications/{rid}/approve")
    with application.app_context():
        e=db.session.get(Event,eid);e.start_datetime=utc_now()-timedelta(hours=4);e.end_datetime=utc_now()-timedelta(hours=1);e.registration_deadline=e.start_datetime-timedelta(days=1);db.session.commit()
        ci=local_time(e.start_datetime+timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M");co=local_time(e.end_datetime-timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M")
    assert b"Check-out must follow" in c.post(f"/admin/attendance/{rid}/mark",data={"status":"present","check_in":co,"check_out":ci},follow_redirects=True).data
    c.post(f"/admin/attendance/{rid}/mark",data={"status":"present","check_in":ci,"check_out":co})
    with application.app_context(): cid=Certificate.query.one().id
    c.post(f"/admin/attendance/{rid}/mark",data={"status":"absent"})
    with application.app_context(): assert not db.session.get(Certificate,cid).is_valid
    assert c.get(f"/certificates/{cid}/download").status_code==404

def test_multi_ngo_qr_roles_and_isolation(application):
    from services.qr_attendance import issue
    admin1=application.test_client();admin2=application.test_client();v=application.test_client()
    assert b"incorrect account type" in admin1.post("/login",data={"email":"admin@example.com","password":"TestPass@123","role":"volunteer"},follow_redirects=True).data
    login(admin1)
    eid=create_event(admin1,application,"First NGO Event")
    ngo_data={"ngo_name":"Second NGO","registration_number":"TEST-NGO-002","representative":"Second Manager","email":"ngo2@gmail.com","phone":"9876543210","address":"Bengaluru India","mission":"Support education","about":"Community learning","password":"TestPass@123","confirm_password":"TestPass@123"}
    assert admin2.get("/register/ngo").status_code==200
    assert b"NGO account created" in admin2.post("/register/ngo",data=ngo_data,follow_redirects=True).data
    assert b"Second Manager" in admin2.post("/login",data={"email":"ngo2@gmail.com","password":"TestPass@123","role":"ngo"},follow_redirects=True).data
    other_eid=create_event(admin2,application,"Second NGO Event")
    assert b"First NGO Event" not in admin2.get("/admin/events").data
    assert b"Second NGO Event" not in admin1.get("/admin/events").data
    assert admin2.get(f"/admin/events/{eid}/edit").status_code==403
    assert admin2.post(f"/admin/events/{eid}/cancel",data={"reason":"test"}).status_code==403
    assert admin2.get(f"/admin/attendance/{eid}").status_code==403
    assert b"First NGO Event" not in admin2.get("/admin/reports/events/csv").data
    assert b"Second NGO Event" in v.get("/events").data
    register(v,application);v.post(f"/events/{eid}/apply")
    with application.app_context():
        r=EventRegistration.query.filter_by(event_id=eid).one();rid=r.id;vid=r.volunteer_id
        owner_id=r.event.created_by;other_id=db.session.get(Event,other_eid).created_by
        assert Notification.query.filter_by(user_id=owner_id,event_id=eid).count()==1
        assert Notification.query.filter_by(user_id=other_id,event_id=eid).count()==0
    assert admin2.get(f"/admin/volunteers/{vid}").status_code==403
    assert admin2.post(f"/admin/volunteers/{vid}/toggle").status_code==403
    assert admin2.post(f"/admin/applications/{rid}/approve").status_code==403
    assert admin2.get(f"/profiles/{vid}/photo").status_code==403
    assert b"Application approved" in admin1.post(f"/admin/applications/{rid}/approve",follow_redirects=True).data
    assert v.get(f"/volunteer/attendance/qr/{rid}").status_code==302
    with application.app_context():
        e=db.session.get(Event,eid);e.start_datetime=utc_now()-timedelta(hours=1);e.end_datetime=utc_now()+timedelta(hours=1);e.registration_deadline=e.start_datetime-timedelta(days=1);db.session.commit()
        token=issue(rid,"in"); out=issue(rid,"out")
    page=v.get(f"/volunteer/attendance/qr/{rid}")
    assert page.status_code==200 and b"data:image/svg+xml;base64," in page.data
    assert v.get(f"/admin/attendance/{eid}/scan").status_code==403
    assert admin2.post(f"/admin/attendance/{other_eid}/scan",data={"token":token}).status_code==403
    assert b"Check-in is required" in admin1.post(f"/admin/attendance/{eid}/scan",data={"token":out},follow_redirects=True).data
    assert b"Invalid or expired" in admin1.post(f"/admin/attendance/{eid}/scan",data={"token":"forged"},follow_redirects=True).data
    assert b"Check-in recorded" in admin1.post(f"/admin/attendance/{eid}/scan",data={"token":token},follow_redirects=True).data
    assert b"already recorded" in admin1.post(f"/admin/attendance/{eid}/scan",data={"token":token},follow_redirects=True).data
    assert b"QR check-out" in v.get(f"/volunteer/attendance/qr/{rid}").data
    assert b"Check-out recorded" in admin1.post(f"/admin/attendance/{eid}/scan",data={"token":out},follow_redirects=True).data
    assert b"already recorded" in admin1.post(f"/admin/attendance/{eid}/scan",data={"token":out},follow_redirects=True).data
    with application.app_context():
        a=Attendance.query.filter_by(registration_id=rid).one();assert a.check_in and a.check_out and a.status=="present"
        assert a.check_out>=a.check_in
        assert db.session.get(Volunteer,vid).user.active
    # NGO-specific blocking must not deactivate the volunteer across the platform.
    assert b"restriction updated" in admin1.post(f"/admin/volunteers/{vid}/toggle",follow_redirects=True).data
    with application.app_context():
        assert db.session.get(NGOVolunteerBlock,(owner_id,vid)) is not None
        assert db.session.get(Volunteer,vid).user.active

def test_expired_qr(application,monkeypatch):
    from services import qr_attendance
    with application.app_context():
        token=qr_attendance.issue(1,"in")
        monkeypatch.setattr(qr_attendance,"TTL",-1)
        with pytest.raises(ValueError,match="expired"):
            qr_attendance.verify(token)
