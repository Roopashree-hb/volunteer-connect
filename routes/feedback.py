from flask import Blueprint, request, redirect, url_for, flash, abort
from flask_login import current_user
from models import db, EventRegistration, Feedback
from services.common import role_required, lock, integer, field, audit, fail
feedback=Blueprint("feedback",__name__)
@feedback.post("/feedback/<int:rid>")
@role_required("volunteer")
def submit(rid):
    lock(); r=db.get_or_404(EventRegistration,rid)
    if r.volunteer_id!=current_user.volunteer.id: abort(403)
    try:
        if r.event.current_status!="completed" or r.status!="approved" or not r.attendance or r.attendance.status!="present": raise ValueError("Feedback is available only after attending a completed event.")
        if r.feedback: raise ValueError("Feedback already submitted.")
        rating=integer("rating",1,5); comments=field("comments",2000,False)
        db.session.add(Feedback(registration_id=r.id,rating=rating,comments=comments)); audit("submitted","feedback",r.id); db.session.commit(); flash("Thank you for your feedback.","success")
    except ValueError as exc: return fail(exc,"volunteer.history")
    return redirect(url_for("volunteer.history"))
