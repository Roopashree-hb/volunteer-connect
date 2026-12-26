"""Organization-scoped queries and guards. Public event listings remain global."""
from flask import abort
from flask_login import current_user
from models import db, Event, EventRegistration, Volunteer, NGOProfile, NGOVolunteerBlock, Activity, NGOSetting

def own_events():
    return Event.query.filter(Event.created_by==current_user.id)

def own_regs():
    return EventRegistration.query.join(Event).filter(Event.created_by==current_user.id)

def own_activities():
    return Activity.query.join(Event).filter(Event.created_by==current_user.id)

def can_access_volunteer(vid):
    return current_user.is_authenticated and current_user.role=="admin" and own_regs().filter(EventRegistration.volunteer_id==vid).first() is not None

def own_volunteers():
    return Volunteer.query.filter(Volunteer.id.in_(own_regs().with_entities(EventRegistration.volunteer_id)))

def require_event(e):
    if e.created_by!=current_user.id: abort(403)
    return e

def own_event(eid):
    return require_event(db.get_or_404(Event,eid))

def own_registration(rid):
    r=db.get_or_404(EventRegistration,rid); require_event(r.event); return r

def blocked(ngo_id,vid):
    return db.session.get(NGOVolunteerBlock,(ngo_id,vid)) is not None

def profile_for_admin():
    # Fresh seed and old test fixtures may create an admin without a profile.
    profile=db.session.get(NGOProfile,current_user.id)
    if not profile:
        legacy=db.session.get(NGOSetting,1)
        profile=NGOProfile(user_id=current_user.id,ngo_name=legacy.ngo_name if legacy else current_user.full_name,email=current_user.email)
        db.session.add(profile)
    return profile
