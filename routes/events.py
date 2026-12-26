from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import current_user
from models import db, Event, EventCategory, EventSkill, Skill, EventRegistration, Feedback, utc_now
from services.common import role_required, field, integer, parse_time, lock, audit, notify, fail
from services.event_status import listings, overlap
from services.uploads import save_event_image, delete_event_image

from services.tenancy import own_events, own_regs, own_event, own_registration, blocked

events=Blueprint("events",__name__)

@events.route("/events")
def browse():
    tab=request.args.get("tab","upcoming")
    if tab not in ("upcoming","recent","ongoing","past","cancelled"): tab="upcoming"
    q=listings(tab)
    search=request.args.get("q","").strip()
    cat=request.args.get("category",type=int)
    if search:
        from models import NGOProfile
        q=q.filter(Event.name.ilike("%"+search+"%") | Event.location.ilike("%"+search+"%") | Event.created_by.in_(NGOProfile.query.filter(NGOProfile.ngo_name.ilike("%"+search+"%")).with_entities(NGOProfile.user_id)))
    if cat: q=q.filter(Event.category_id==cat)
    for key, column, op in [("from",Event.start_datetime,"ge"),("to",Event.start_datetime,"lt")]:
        val=request.args.get(key)
        if val:
            try:
                from datetime import date,timedelta
                day=date.fromisoformat(val)+(timedelta(days=1) if key=="to" else timedelta())
                dt=parse_time(day.isoformat()+"T00:00")
                q=q.filter(column>=dt if op=="ge" else column<dt)
            except ValueError: flash("Invalid date filter.","warning")
    return render_template("events/list.html",events=q.all(),categories=EventCategory.query.order_by(EventCategory.name).all(),tab=tab)

@events.route("/events/<int:eid>")
def detail(eid):
    e=db.get_or_404(Event,eid)
    if e.status=="draft" and (not current_user.is_authenticated or current_user.role!="admin" or e.created_by!=current_user.id): abort(404)
    reg=None
    if current_user.is_authenticated and current_user.role=="volunteer":
        reg=EventRegistration.query.filter_by(event_id=e.id,volunteer_id=current_user.volunteer.id).first()
    feedback=Feedback.query.join(EventRegistration).filter(EventRegistration.event_id==e.id).all()
    return render_template("events/detail.html",event=e,registration=reg,rating=round(sum(f.rating for f in feedback)/len(feedback),1) if feedback else None)

@events.route("/admin/events")
@role_required("admin")
def manage():
    return render_template("admin/events.html",events=own_events().order_by(Event.created_at.desc(),Event.id.desc()).all())

@events.route("/admin/events/new",methods=["GET","POST"])
@events.route("/admin/events/<int:eid>/edit",methods=["GET","POST"])
@role_required("admin")
def edit(eid=None):
    e=own_event(eid) if eid else None
    if e and e.current_status not in ("upcoming","draft"):
        flash("Only future or draft events can be edited.","warning")
        return redirect(url_for("events.manage"))
    if request.method=="POST":
        image=None
        try:
            lock()
            e=own_event(eid) if eid else Event(created_by=current_user.id)
            if eid and e.current_status not in ("upcoming","draft"): raise ValueError("Event can no longer be edited.")
            start=parse_time(request.form.get("start_datetime")); end=parse_time(request.form.get("end_datetime")); deadline=parse_time(request.form.get("registration_deadline"))
            if start<=utc_now() or end<=start or deadline>start or deadline<=utc_now() and (not eid or deadline!=e.registration_deadline):
                raise ValueError("Start must be in the future, end after start, and registration deadline before or at start (new deadlines must be future).")
            capacity=integer("capacity",1,100000); cat=integer("category_id",1)
            if not db.session.get(EventCategory,cat): raise ValueError("Choose a valid category.")
            if eid and capacity<e.approved_count: raise ValueError("Capacity cannot be lower than approved volunteers.")
            old=(e.start_datetime,e.end_datetime,e.location,e.status) if eid else None
            status=request.form.get("status","upcoming")
            if status not in ("draft","upcoming"): raise ValueError("Invalid event status.")
            if eid and e.registrations and status=="draft": raise ValueError("An event with applications cannot be made a draft.")
            e.name=field("name",150); e.description=field("description",5000); e.location=field("location"); e.coordinator=field("coordinator",100)
            e.category_id=cat; e.start_datetime=start; e.end_datetime=end; e.registration_deadline=deadline; e.capacity=capacity; e.status=status
            ids=set(request.form.getlist("skills"))
            if not ids.issubset({str(s.id) for s in Skill.query.all()}): raise ValueError("Invalid skills.")
            if eid and any(overlap(r.volunteer_id,e) for r in e.registrations if r.status=="approved"): raise ValueError("New timings conflict with an approved volunteer's other event.")
            image,err=save_event_image(request.files.get("image"))
            if err: raise ValueError(err)
            oldimage=e.image
            if image: e.image=image
            db.session.add(e); db.session.flush()
            EventSkill.query.filter_by(event_id=e.id).delete()
            for sid in ids: db.session.add(EventSkill(event_id=e.id,skill_id=int(sid)))
            if old and old!=(start,end,e.location,status):
                from models import Notification
                Notification.query.filter_by(event_id=e.id,notification_type="reminder").delete()
                for r in e.registrations:
                    if r.status in ("approved","pending"): notify(r.volunteer.user_id,"Event changed",f"{e.name} has been rescheduled or updated. Check the new details.","rescheduled",e.id)
            audit("edited" if eid else "created","event",e.id)
            db.session.commit()
            if image and oldimage: delete_event_image(oldimage)
            flash("Event saved.","success")
            return redirect(url_for("events.manage"))
        except ValueError as exc:
            if image: delete_event_image(image)
            return fail(exc,"events.edit",eid=eid)
    return render_template("admin/event_form.html",event=e,categories=EventCategory.query.order_by(EventCategory.name).all(),skills=Skill.query.order_by(Skill.name).all())

@events.post("/admin/events/<int:eid>/cancel")
@role_required("admin")
def cancel(eid):
    lock(); e=own_event(eid)
    if e.current_status not in ("upcoming","ongoing"):
        return fail("Only upcoming or ongoing events can be cancelled.","events.manage")
    try: reason=field("reason",1000)
    except ValueError as exc: return fail(exc,"events.manage")
    e.status="cancelled"; e.cancellation_reason=reason
    for r in e.registrations:
        if r.status in ("pending","approved"):
            notify(r.volunteer.user_id,"Event cancelled",f"{e.name}: {reason}","cancelled",e.id)
        if r.attendance and r.attendance.certificate: r.attendance.certificate.is_valid=False
    audit("cancelled","event",e.id,reason); db.session.commit(); flash("Event cancelled; history retained.","success")
    return redirect(url_for("events.manage"))

@events.post("/admin/events/<int:eid>/delete")
@role_required("admin")
def delete(eid):
    lock(); e=own_event(eid)
    if e.status!="draft" or e.registrations or e.activity: return fail("Only unused draft events can be deleted.","events.manage")
    image=e.image
    EventSkill.query.filter_by(event_id=e.id).delete(); audit("deleted draft","event",e.id); db.session.delete(e); db.session.commit()
    delete_event_image(image); flash("Draft deleted.","success")
    return redirect(url_for("events.manage"))

@events.post("/events/<int:eid>/apply")
@role_required("volunteer")
def apply(eid):
    lock(); e=db.get_or_404(Event,eid); vid=current_user.volunteer.id
    if blocked(e.created_by,vid): return fail("This NGO has restricted your applications.","events.detail",eid=eid)
    if not e.registration_open: return fail("Registration is closed or fully booked.","events.detail",eid=eid)
    if EventRegistration.query.filter_by(event_id=e.id,volunteer_id=vid).first(): return fail("You already have an application for this event.","events.detail",eid=eid)
    if overlap(vid,e): return fail("This event conflicts with an approved event.","events.detail",eid=eid)
    r=EventRegistration(event_id=e.id,volunteer_id=vid,status="pending"); db.session.add(r); db.session.flush()
    from models import User
    for admin in User.query.filter_by(id=e.created_by,role="admin",active=True): notify(admin.id,"New application",f"{current_user.full_name} applied for {e.name}.","application",e.id)
    audit("applied","registration",r.id); db.session.commit(); flash("Application submitted.","success")
    return redirect(url_for("events.detail",eid=eid))

@events.post("/applications/<int:rid>/withdraw")
@role_required("volunteer")
def withdraw(rid):
    lock(); r=db.get_or_404(EventRegistration,rid)
    if r.volunteer_id!=current_user.volunteer.id: abort(403)
    if r.status not in ("pending","approved") or r.event.current_status!="upcoming": return fail("This application cannot be withdrawn now.","volunteer.applications")
    r.status="withdrawn"; r.withdrawn_at=utc_now(); audit("withdrawn","registration",r.id); db.session.commit(); flash("Application withdrawn.","success")
    return redirect(url_for("volunteer.applications"))

@events.route("/admin/applications")
@role_required("admin")
def applications():
    q=own_regs()
    status=request.args.get("status")
    if status in ("pending","approved","rejected","withdrawn"): q=q.filter_by(status=status)
    event_id=request.args.get("event",type=int)
    if event_id: q=q.filter_by(event_id=event_id)
    return render_template("admin/applications.html",registrations=q.order_by(EventRegistration.applied_at.desc(),EventRegistration.id.desc()).all(),events=own_events().order_by(Event.created_at.desc()).all())

@events.post("/admin/applications/<int:rid>/<action>")
@role_required("admin")
def review(rid,action):
    lock(); r=own_registration(rid); e=r.event
    if action not in ("approve","reject") or r.status!="pending": return fail("Invalid application action.","events.applications")
    if action=="approve":
        if e.current_status!="upcoming" or e.available_slots<=0 or not r.volunteer.user.active or blocked(e.created_by,r.volunteer_id) or overlap(r.volunteer_id,e):
            return fail("Cannot approve: event unavailable, capacity reached, inactive volunteer or overlapping event.","events.applications")
    r.status="approved" if action=="approve" else "rejected"; r.reviewed_at=utc_now(); r.reviewed_by=current_user.id
    r.remarks=request.form.get("remarks","").strip()[:1000]
    notify(r.volunteer.user_id,"Application "+r.status,f"Your application for {e.name} was {r.status}. {r.remarks}",r.status,e.id)
    audit(r.status,"registration",r.id); db.session.commit(); flash("Application "+r.status+".","success")
    return redirect(url_for("events.applications"))

@events.get("/ngos")
def ngo_directory():
    from models import NGOProfile, User
    profiles=NGOProfile.query.join(User).filter(User.active==True,User.role=="admin").order_by(NGOProfile.ngo_name).all()
    return render_template("events/ngos.html",profiles=profiles)

@events.get("/ngos/<int:ngo_id>")
def ngo_public(ngo_id):
    from models import NGOProfile
    profile=db.get_or_404(NGOProfile,ngo_id)
    if not profile.user.active or profile.user.role!="admin": abort(404)
    return render_template("events/ngo_profile.html",profile=profile,events=listings().filter(Event.created_by==ngo_id).all())
