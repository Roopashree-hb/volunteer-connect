from functools import wraps
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from flask import abort, current_app, request, flash, redirect, url_for
from flask_login import current_user, login_required
from sqlalchemy import text
from models import db, AuditLog, Notification, utc_now

def role_required(role):
    def decorate(fn):
        @wraps(fn)
        @login_required
        def wrapper(*args, **kwargs):
            if current_user.role != role:
                abort(403)
            return fn(*args, **kwargs)
        return wrapper
    return decorate

def local_time(value):
    return value.replace(tzinfo=timezone.utc).astimezone(ZoneInfo(current_app.config["APP_TIMEZONE"])) if value else None

def parse_time(value):
    try:
        dt = datetime.fromisoformat(value)
        if dt.tzinfo is not None:
            raise ValueError()
        return dt.replace(tzinfo=ZoneInfo(current_app.config["APP_TIMEZONE"])).astimezone(timezone.utc).replace(tzinfo=None)
    except (TypeError, ValueError):
        raise ValueError("Enter a valid date and time.")

def field(name, maximum=255, required=True):
    value = request.form.get(name, "").strip()
    if required and not value:
        raise ValueError(name.replace("_", " ").capitalize() + " is required.")
    if len(value) > maximum:
        raise ValueError(name.replace("_", " ").capitalize() + " is too long.")
    return value

def integer(name, minimum=0, maximum=10000000):
    try:
        value = int(request.form.get(name, ""))
    except ValueError:
        raise ValueError(name.replace("_", " ").capitalize() + " must be a number.")
    if not minimum <= value <= maximum:
        raise ValueError(name.replace("_", " ").capitalize() + " is outside the allowed range.")
    return value

def lock():
    # SQLite serializes writes. Start the transaction before reading capacity/overlap.
    db.session.rollback()
    if db.engine.dialect.name == "sqlite":
        db.session.execute(text("BEGIN IMMEDIATE"))

def audit(action, kind, entity_id=None, details=None):
    db.session.add(AuditLog(user_id=current_user.id, action=action, entity_type=kind, entity_id=entity_id, details=details))

def notify(user_id, title, message, kind="general", event_id=None):
    db.session.add(Notification(user_id=user_id,title=title,message=message,notification_type=kind,event_id=event_id))

def fail(error, endpoint, **kwargs):
    db.session.rollback()
    flash(str(error), "danger")
    return redirect(url_for(endpoint, **kwargs))
