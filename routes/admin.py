from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import current_user
from models import db, User, Volunteer, Skill, VolunteerSkill, Interest, VolunteerInterest, Availability, Event, EventRegistration, Attendance, Activity, ActivityImage, NGOSetting, AuditLog, Feedback, utc_now
from services.common import role_required, field, integer, lock, audit, fail
from services.uploads import save_event_image, delete_event_image

from models import NGOProfile, NGOVolunteerBlock
from services.tenancy import own_events, own_regs, own_activities, own_volunteers, own_event, can_access_volunteer, profile_for_admin, require_event

admin=Blueprint("admin",__name__)
@admin.get("/admin/volunteers")
@role_required("admin")
def volunteers():
    q=own_volunteers().join(User)
    search=request.args.get("q","").strip()
    if search: q=q.filter(User.full_name.ilike("%"+search+"%")|User.email.ilike("%"+search+"%"))
    skill=request.args.get("skill",type=int)
    if skill: q=q.join(VolunteerSkill).filter(VolunteerSkill.skill_id==skill)
    active=request.args.get("active")
    if active in ("yes","no"): q=q.filter(User.active==(active=="yes"))
    return render_template("admin/volunteers.html",volunteers=q.order_by(User.created_at.desc(),User.id.desc()).all(),skills=Skill.query.order_by(Skill.name).all(),blocked_ids={b.volunteer_id for b in NGOVolunteerBlock.query.filter_by(ngo_id=current_user.id)})

@admin.get("/admin/volunteers/<int:vid>")
@role_required("admin")
def profile(vid):
    if not can_access_volunteer(vid): abort(403)
    v=db.get_or_404(Volunteer,vid)
    skills=Skill.query.join(VolunteerSkill).filter(VolunteerSkill.volunteer_id==vid).all()
    interests=Interest.query.join(VolunteerInterest).filter(VolunteerInterest.volunteer_id==vid).all()
    availability=Availability.query.filter_by(volunteer_id=vid).all()
    return render_template("admin/profile.html",v=v,skills=skills,interests=interests,availability=availability,registrations=own_regs().filter(EventRegistration.volunteer_id==vid).all())

@admin.post("/admin/volunteers/<int:vid>/toggle")
@role_required("admin")
def toggle(vid):
    lock()
    if not can_access_volunteer(vid): abort(403)
    b=db.session.get(NGOVolunteerBlock,(current_user.id,vid))
    if b: db.session.delete(b)
    else: db.session.add(NGOVolunteerBlock(ngo_id=current_user.id,volunteer_id=vid))
    audit("unblocked" if b else "blocked","volunteer",vid); db.session.commit(); flash("NGO-specific restriction updated.","success")
    return redirect(url_for("admin.volunteers"))

@admin.route("/admin/settings",methods=["GET","POST"])
@role_required("admin")
def settings():
    s=profile_for_admin()
    if request.method=="POST":
        uploads=[]
        try:
            s=profile_for_admin()
            for name,length in [("ngo_name",150),("tagline",255),("about",5000),("mission",5000),("vision",5000),("email",150),("phone",20),("address",500),("website_url",255),("facebook_url",255),("instagram_url",255),("linkedin_url",255)]:
                value=field(name,length,name=="ngo_name")
                if name.endswith("_url") and value and not value.startswith(("https://","http://")): raise ValueError("Website links must use http or https.")
                if name=="email" and value:
                    from services.validations import validate_email_address
                    value,err=validate_email_address(value)
                    if err: raise ValueError(err)
                setattr(s,name,value)
            old=[]
            for key in ("logo","hero_image"):
                path,err=save_event_image(request.files.get(key))
                if err: raise ValueError(err)
                if path: uploads.append(path); old.append(getattr(s,key)); setattr(s,key,path)
            db.session.add(s); audit("updated","settings",current_user.id); db.session.commit()
            # Legacy branding assets may be shared with original platform settings; retain them.
            flash("Settings updated.","success")
            return redirect(url_for("admin.settings"))
        except ValueError as exc:
            for path in uploads: delete_event_image(path)
            return fail(exc,"admin.settings")
    db.session.commit()
    return render_template("admin/settings.html",settings=s)

@admin.get("/admin/activities")
@role_required("admin")
def activities():
    return render_template("admin/activities.html",events=own_events().filter(Event.end_datetime<=utc_now(),Event.status.notin_(["draft","cancelled"])).order_by(Event.end_datetime.desc()).all(),activities=own_activities().order_by(Activity.created_at.desc()).all())

@admin.route("/admin/activities/<int:eid>",methods=["GET","POST"])
@role_required("admin")
def activity(eid):
    e=own_event(eid)
    if e.current_status!="completed": return fail("Activity reports are available after completion.","admin.activities")
    a=e.activity
    if request.method=="POST":
        uploads=[]
        try:
            a=a or Activity(event_id=e.id,created_by=current_user.id)
            a.title=field("title",150); a.summary=field("summary",10000); a.achievements=field("achievements",5000,False); a.challenges=field("challenges",5000,False); a.beneficiaries=integer("beneficiaries",0)
            a.is_published=request.form.get("published")=="yes"
            db.session.add(a); db.session.flush()
            for file in request.files.getlist("images"):
                path,err=save_event_image(file)
                if err: raise ValueError(err)
                if path:
                    uploads.append(path); db.session.add(ActivityImage(activity_id=a.id,image_path=path,caption=a.title))
            audit("saved","activity",a.id); db.session.commit(); flash("Activity report saved.","success")
            return redirect(url_for("admin.activities"))
        except ValueError as exc:
            for path in uploads: delete_event_image(path)
            return fail(exc,"admin.activity",eid=eid)
    return render_template("admin/activity_form.html",event=e,activity=a)

@admin.post("/admin/activity-images/<int:iid>/delete")
@role_required("admin")
def delete_image(iid):
    image=db.get_or_404(ActivityImage,iid); require_event(image.activity.event); eid=image.activity.event_id; path=image.image_path
    db.session.delete(image); audit("deleted","activity_image",iid); db.session.commit(); delete_event_image(path)
    return redirect(url_for("admin.activity",eid=eid))

@admin.get("/admin/feedback")
@role_required("admin")
def feedback():
    return render_template("admin/feedback.html",feedback=Feedback.query.join(EventRegistration).join(Event).filter(Event.created_by==current_user.id).order_by(Feedback.created_at.desc()).all())

@admin.get("/admin/audit")
@role_required("admin")
def logs():
    return render_template("admin/audit.html",logs=AuditLog.query.filter_by(user_id=current_user.id).order_by(AuditLog.created_at.desc()).limit(300).all())
