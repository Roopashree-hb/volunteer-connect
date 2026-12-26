from pathlib import Path
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, send_from_directory, current_app
from flask_login import current_user, login_required
from sqlalchemy.exc import IntegrityError
from models import db, Volunteer, User, Skill, Interest, VolunteerSkill, VolunteerInterest, Availability, EventRegistration, Attendance, Event, Notification, utc_now
from services.common import role_required, audit, fail
from services.validations import validate_full_name,validate_email_address,validate_phone,validate_date_of_birth,validate_address,validate_availability
from services.uploads import save_profile_photo,delete_profile_photo
from routes.auth import DAYS

volunteer=Blueprint("volunteer",__name__)
@volunteer.route("/volunteer/profile",methods=["GET","POST"])
@role_required("volunteer")
def profile():
    v=current_user.volunteer
    skills=Skill.query.order_by(Skill.name).all(); interests=Interest.query.order_by(Interest.name).all()
    if request.method=="POST":
        filename=None
        try:
            name=request.form.get("full_name","").strip(); phone=request.form.get("phone","").strip(); addr=request.form.get("address","").strip()
            email,err=validate_email_address(request.form.get("email","").strip())
            dob,err2=validate_date_of_birth(request.form.get("date_of_birth",""))
            for error in (validate_full_name(name),validate_phone(phone),validate_address(addr),err,err2):
                if error: raise ValueError(error)
            if User.query.filter(User.email==email,User.id!=current_user.id).first(): raise ValueError("Email already registered.")
            s=set(request.form.getlist("skills")); i=set(request.form.getlist("interests"))
            if not s or not s.issubset({str(x.id) for x in skills}) or not i or not i.issubset({str(x.id) for x in interests}): raise ValueError("Select valid skills and interests.")
            days=set(request.form.getlist("availability_days"))
            if not days: raise ValueError("Choose at least one available day.")
            av=[]
            for day in days:
                start,end,err=validate_availability(day,request.form.get("start_"+day,""),request.form.get("end_"+day,""))
                if err: raise ValueError(day+": "+err)
                av.append(Availability(volunteer_id=v.id,day=day,start_time=start,end_time=end))
            filename,error=save_profile_photo(request.files.get("profile_photo"))
            if error: raise ValueError(error)
            old=v.profile_photo
            current_user.full_name=name; current_user.email=email; v.phone=phone; v.date_of_birth=dob; v.address=addr
            if filename: v.profile_photo=filename
            elif request.form.get("remove_photo"): v.profile_photo=None
            VolunteerSkill.query.filter_by(volunteer_id=v.id).delete(); VolunteerInterest.query.filter_by(volunteer_id=v.id).delete(); Availability.query.filter_by(volunteer_id=v.id).delete()
            db.session.add_all([VolunteerSkill(volunteer_id=v.id,skill_id=int(x)) for x in s]+[VolunteerInterest(volunteer_id=v.id,interest_id=int(x)) for x in i]+av)
            audit("updated","volunteer",v.id); db.session.commit()
            if old and (filename or request.form.get("remove_photo")): delete_profile_photo(old)
            flash("Profile updated.","success"); return redirect(url_for("volunteer.profile"))
        except (ValueError,IntegrityError) as exc:
            delete_profile_photo(filename)
            return fail(exc if isinstance(exc,ValueError) else "Unable to save profile; email may already exist.","volunteer.profile")
    return render_template("volunteer/profile.html",v=v,skills=skills,interests=interests,days=DAYS,selected_skills={x.skill_id for x in VolunteerSkill.query.filter_by(volunteer_id=v.id)},selected_interests={x.interest_id for x in VolunteerInterest.query.filter_by(volunteer_id=v.id)},availability={a.day:a for a in Availability.query.filter_by(volunteer_id=v.id)})

@volunteer.get("/profiles/<int:vid>/photo")
@login_required
def photo(vid):
    v=db.get_or_404(Volunteer,vid)
    from services.tenancy import can_access_volunteer
    if (current_user.role=="admin" and not can_access_volunteer(vid)) or (current_user.role!="admin" and v.user_id!=current_user.id): abort(403)
    if not v.profile_photo: abort(404)
    return send_from_directory(Path(current_app.instance_path)/"uploads"/"profiles",v.profile_photo,max_age=0)

@volunteer.get("/volunteer/applications")
@role_required("volunteer")
def applications():
    return render_template("volunteer/applications.html",registrations=EventRegistration.query.filter_by(volunteer_id=current_user.volunteer.id).order_by(EventRegistration.applied_at.desc()).all())

@volunteer.get("/volunteer/attendance")
@role_required("volunteer")
def history():
    rows=Attendance.query.join(EventRegistration).join(Event).filter(EventRegistration.volunteer_id==current_user.volunteer.id).order_by(Event.start_datetime.desc()).all()
    return render_template("volunteer/history.html",rows=rows)

@volunteer.get("/notifications")
@login_required
def notifications():
    return render_template("notifications.html",notifications=Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc(),Notification.id.desc()).all())

@volunteer.post("/notifications/<int:nid>/read")
@login_required
def read(nid):
    n=db.get_or_404(Notification,nid)
    if n.user_id!=current_user.id: abort(403)
    n.is_read=True; n.read_at=utc_now(); db.session.commit()
    return redirect(url_for("volunteer.notifications"))

@volunteer.post("/notifications/read-all")
@login_required
def read_all():
    for n in Notification.query.filter_by(user_id=current_user.id,is_read=False):
        n.is_read=True; n.read_at=utc_now()
    db.session.commit()
    return redirect(url_for("volunteer.notifications"))
