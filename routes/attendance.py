from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import current_user
from models import db, Event, EventRegistration, Attendance, utc_now
from services.common import role_required, parse_time, lock, audit, fail
from services.notifications import sync_certificate

from services.tenancy import own_events, own_event, own_registration

attendance=Blueprint("attendance",__name__)
@attendance.get("/admin/attendance")
@role_required("admin")
def index():
    return render_template("admin/attendance_index.html",events=own_events().filter(Event.status.notin_(["draft","cancelled"]),Event.start_datetime<=utc_now()).order_by(Event.start_datetime.desc()).all())

@attendance.get("/admin/attendance/<int:eid>")
@role_required("admin")
def sheet(eid):
    e=own_event(eid)
    return render_template("admin/attendance.html",event=e,registrations=EventRegistration.query.filter_by(event_id=eid,status="approved").order_by(EventRegistration.applied_at.desc()).all())

@attendance.post("/admin/attendance/<int:rid>/mark")
@role_required("admin")
def mark(rid):
    lock(); r=own_registration(rid); e=r.event
    try:
        if r.status!="approved" or e.current_status not in ("ongoing","completed"): raise ValueError("Attendance is only available for approved volunteers after the event starts.")
        status=request.form.get("status")
        if status not in ("present","absent","pending"): raise ValueError("Invalid attendance status.")
        ci=parse_time(request.form.get("check_in")) if request.form.get("check_in") and status=="present" else None
        co=parse_time(request.form.get("check_out")) if request.form.get("check_out") and status=="present" else None
        if status=="present" and not ci: raise ValueError("Present volunteers need a check-in time.")
        if ci and not e.start_datetime<=ci<=min(e.end_datetime,utc_now()): raise ValueError("Check-in must be within the event and not in the future.")
        if co and (not ci or not ci<=co<=min(e.end_datetime,utc_now())): raise ValueError("Check-out must follow check-in and be within the event.")
        a=r.attendance or Attendance(registration_id=r.id)
        a.status=status; a.check_in=ci; a.check_out=co; a.marked_by=current_user.id; a.remarks=request.form.get("remarks","")[:1000]
        db.session.add(a); db.session.flush(); sync_certificate(a)
        audit("marked","attendance",a.id); db.session.commit(); flash("Attendance saved.","success")
    except ValueError as exc: return fail(exc,"attendance.sheet",eid=e.id)
    return redirect(url_for("attendance.sheet",eid=e.id))

@attendance.get("/volunteer/attendance/qr/<int:rid>")
@role_required("volunteer")
def qr_pass(rid):
    from flask import abort, make_response
    from services.qr_attendance import issue, svg, TTL
    r=db.get_or_404(EventRegistration,rid)
    if r.volunteer_id!=current_user.volunteer.id: abort(403)
    if r.status!="approved" or r.event.current_status!="ongoing":
        return fail("QR attendance is available only during an approved ongoing event.","volunteer.applications")
    a=r.attendance
    if a and a.check_out:
        return fail("You have already checked out.","volunteer.history")
    phase="out" if a and a.status=="present" and a.check_in else "in"
    token=issue(r.id,phase)
    from base64 import b64encode
    qr=b64encode(svg(token).encode("utf-8")).decode("ascii")
    response=make_response(render_template("volunteer/qr_pass.html",registration=r,token=token,qr=qr,phase=phase,ttl=TTL))
    response.headers["Cache-Control"]="no-store"
    return response

@attendance.route("/admin/attendance/<int:eid>/scan",methods=["GET","POST"])
@role_required("admin")
def scan(eid):
    from services.qr_attendance import verify
    e=own_event(eid)
    if request.method=="POST":
        try:
            lock();e=own_event(eid)
            token=request.form.get("token","").strip()
            if not token or len(token)>1000: raise ValueError("Enter a valid attendance code.")
            data=verify(token)
            r=own_registration(data["r"])
            if r.event_id!=e.id or r.status!="approved" or not r.volunteer.user.active:
                raise ValueError("This volunteer is not approved for the selected event.")
            now=utc_now()
            if not e.start_datetime<=now<e.end_datetime or e.current_status!="ongoing": raise ValueError("QR attendance is available only during the event.")
            a=r.attendance
            if data["p"]=="in":
                if a and (a.check_in or a.check_out): raise ValueError("Check-in already recorded.")
                a=a or Attendance(registration_id=r.id)
                a.status="present";a.check_in=now;a.check_out=None
                label="Check-in"
            else:
                if not a or a.status!="present" or not a.check_in: raise ValueError("Check-in is required before check-out.")
                if a.check_out: raise ValueError("Check-out already recorded.")
                a.check_out=now;label="Check-out"
            a.marked_by=current_user.id;a.remarks=(a.remarks or "")+" [QR "+label.lower()+"]"
            db.session.add(a);db.session.flush()
            audit("qr_"+data["p"],"attendance",a.id)
            db.session.commit();flash(f"{label} recorded for {r.volunteer.user.full_name}.","success")
            return redirect(url_for("attendance.scan",eid=eid))
        except ValueError as exc: return fail(exc,"attendance.scan",eid=eid)
    return render_template("admin/qr_scan.html",event=e)
