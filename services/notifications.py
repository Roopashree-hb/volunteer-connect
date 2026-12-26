from datetime import timedelta
from models import db, Notification, Attendance, EventRegistration, Event, Certificate, utc_now
from services.common import notify, local_time

def sync_certificate(record):
    reg=record.registration
    eligible=reg.status=="approved" and reg.event.current_status=="completed" and record.status=="present" and record.hours>0
    cert=record.certificate
    if not eligible:
        if cert: cert.is_valid=False
        return
    new=cert is None
    if new:
        cert=Certificate(attendance_id=record.id)
    cert.volunteer_name=reg.volunteer.user.full_name
    cert.event_name=reg.event.name
    cert.event_date=local_time(reg.event.start_datetime).date()
    cert.volunteering_hours=record.hours
    cert.is_valid=True
    if new:
        db.session.add(cert)
        notify(reg.volunteer.user_id,"Certificate ready",f"Your certificate for {reg.event.name} is available.","certificate",reg.event_id)

def maintenance():
    from services.event_status import synchronize
    synchronize()
    now=utc_now()
    regs=EventRegistration.query.join(Event).filter(EventRegistration.status=="approved",Event.status.notin_(["draft","cancelled"]),Event.start_datetime>now,Event.start_datetime<=now+timedelta(days=1)).all()
    for reg in regs:
        if not Notification.query.filter_by(user_id=reg.volunteer.user_id,event_id=reg.event_id,notification_type="reminder").first():
            notify(reg.volunteer.user_id,"Upcoming event",f"{reg.event.name} starts within 24 hours.","reminder",reg.event_id)
    for a in Attendance.query.join(EventRegistration).join(Event).filter(Event.end_datetime<=now).all():
        if a.status=="present" and a.hours>0 and (not a.certificate or not a.certificate.is_valid) and a.registration.event.current_status=="completed" and a.registration.status=="approved":
            sync_certificate(a)
    db.session.commit()
