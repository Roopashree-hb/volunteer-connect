from models import Event, EventRegistration, utc_now, db

def visible_events():
    return Event.query.filter(Event.status.notin_(["draft","cancelled"]))

def listings(tab="upcoming"):
    now=utc_now()
    if tab=="cancelled":
        return Event.query.filter_by(status="cancelled").order_by(Event.updated_at.desc(),Event.id.desc())
    q=visible_events()
    if tab=="past":
        return q.filter(Event.end_datetime<=now).order_by(Event.end_datetime.desc(),Event.id.desc())
    if tab=="ongoing":
        return q.filter(Event.start_datetime<=now,Event.end_datetime>now).order_by(Event.start_datetime.desc(),Event.id.desc())
    q=q.filter(Event.start_datetime>now)
    return q.order_by(Event.created_at.desc(),Event.id.desc()) if tab=="recent" else q.order_by(Event.start_datetime,Event.id)

def overlap(volunteer_id, event, exclude_id=None):
    q=EventRegistration.query.join(Event).filter(
        EventRegistration.volunteer_id==volunteer_id,
        EventRegistration.status=="approved",
        Event.status.notin_(["cancelled","draft"]),
        Event.start_datetime<event.end_datetime,
        Event.end_datetime>event.start_datetime,
        Event.id!=event.id)
    if exclude_id is not None:
        q=q.filter(EventRegistration.id!=exclude_id)
    return q.first() is not None

def synchronize():
    now=utc_now()
    for e in visible_events().filter(Event.end_datetime<=now,Event.status!="completed"):
        e.status="completed"
    for e in visible_events().filter(Event.start_datetime<=now,Event.end_datetime>now,Event.status!="ongoing"):
        e.status="ongoing"
    for e in visible_events().filter(Event.start_datetime>now,Event.status!="upcoming"):
        e.status="upcoming"
