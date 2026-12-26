
import sqlite3
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.engine import Engine

db = SQLAlchemy()


@event.listens_for(Engine, "connect")
def enable_sqlite_foreign_keys(
    dbapi_connection, connection_record
):
    if isinstance(dbapi_connection, sqlite3.Connection):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.close()

from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


# 1. Users Table
class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)

    full_name = db.Column(
        db.String(100), nullable=False
    )

    email = db.Column(
        db.String(150), unique=True,
        nullable=False, index=True
    )

    password_hash = db.Column(
        db.String(255), nullable=False
    )

    role = db.Column(
        db.String(20),
        nullable=False,
        default="volunteer"
    )

    active = db.Column(
        db.Boolean, default=True, nullable=False
    )

    created_at = db.Column(
        db.DateTime, default=utc_now,
        nullable=False
    )

    volunteer = db.relationship(
        "Volunteer",
        backref="user",
        uselist=False
    )

    __table_args__ = (
        db.CheckConstraint(
            "role IN ('admin', 'volunteer')",
            name="valid_user_role"
        ),
    )

    @property
    def is_active(self):
        return self.active

    def set_password(self, password):
        self.password_hash = generate_password_hash(
            password
        )

    def check_password(self, password):
        return check_password_hash(
            self.password_hash, password
        )


# 2. Volunteers Table
class Volunteer(db.Model):
    __tablename__ = "volunteers"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        unique=True,
        nullable=False
    )

    phone = db.Column(
        db.String(20), nullable=False
    )

    date_of_birth = db.Column(
        db.Date, nullable=False
    )

    address = db.Column(
        db.Text, nullable=False
    )

    profile_photo = db.Column(db.String(255))

    created_at = db.Column(
        db.DateTime, default=utc_now,
        nullable=False
    )


# 3. Skills Table
class Skill(db.Model):
    __tablename__ = "skills"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(
        db.String(100),
        unique=True,
        nullable=False
    )


# 4. Volunteer Skills Table
class VolunteerSkill(db.Model):
    __tablename__ = "volunteer_skills"

    volunteer_id = db.Column(
        db.Integer,
        db.ForeignKey("volunteers.id"),
        primary_key=True
    )

    skill_id = db.Column(
        db.Integer,
        db.ForeignKey("skills.id"),
        primary_key=True
    )


# 5. Interests Table
class Interest(db.Model):
    __tablename__ = "interests"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(
        db.String(100),
        unique=True,
        nullable=False
    )


# 6. Volunteer Interests Table
class VolunteerInterest(db.Model):
    __tablename__ = "volunteer_interests"

    volunteer_id = db.Column(
        db.Integer,
        db.ForeignKey("volunteers.id"),
        primary_key=True
    )

    interest_id = db.Column(
        db.Integer,
        db.ForeignKey("interests.id"),
        primary_key=True
    )


# 7. Availability Table
class Availability(db.Model):
    __tablename__ = "availability"

    id = db.Column(db.Integer, primary_key=True)

    volunteer_id = db.Column(
        db.Integer,
        db.ForeignKey("volunteers.id"),
        nullable=False
    )

    day = db.Column(
        db.String(15), nullable=False
    )

    start_time = db.Column(
        db.Time, nullable=False
    )

    end_time = db.Column(
        db.Time, nullable=False
    )

    __table_args__ = (
        db.CheckConstraint(
            "end_time > start_time",
            name="valid_availability_time"
        ),
        db.CheckConstraint(
            "day IN ('Monday', 'Tuesday', 'Wednesday', "
            "'Thursday', 'Friday', 'Saturday', 'Sunday')",
            name="valid_availability_day"
        ),
        db.UniqueConstraint(
            "volunteer_id", "day",
            "start_time", "end_time",
            name="unique_availability"
        ),
    )

# 8. Event Categories Table
class EventCategory(db.Model):
    __tablename__ = "event_categories"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(
        db.String(100),
        unique=True,
        nullable=False
    )

    description = db.Column(db.Text)


# 9. Events Table
class Event(db.Model):
    __tablename__ = "events"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(
        db.String(150), nullable=False
    )

    description = db.Column(
        db.Text, nullable=False
    )

    category_id = db.Column(
        db.Integer,
        db.ForeignKey("event_categories.id"),
        nullable=False
    )

    start_datetime = db.Column(
        db.DateTime, nullable=False, index=True
    )

    end_datetime = db.Column(
        db.DateTime, nullable=False, index=True
    )

    registration_deadline = db.Column(
        db.DateTime, nullable=False
    )

    location = db.Column(
        db.String(255), nullable=False
    )

    capacity = db.Column(
        db.Integer, nullable=False
    )

    coordinator = db.Column(
        db.String(100), nullable=False
    )

    image = db.Column(db.String(255))

    status = db.Column(
        db.String(20),
        default="upcoming",
        nullable=False
    )

    created_by = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False
    )

    updated_at = db.Column(
        db.DateTime,
        default=utc_now,
        onupdate=utc_now,
        nullable=False
    )

    cancellation_reason = db.Column(db.Text)

    category = db.relationship(
        "EventCategory", backref="events"
    )

    creator = db.relationship("User")

    __table_args__ = (
        db.CheckConstraint(
            "capacity > 0",
            name="valid_event_capacity"
        ),
        db.CheckConstraint(
            "end_datetime > start_datetime",
            name="valid_event_duration"
        ),
        db.CheckConstraint(
            "registration_deadline <= start_datetime",
            name="valid_registration_deadline"
        ),
        db.CheckConstraint(
            "status IN ('draft', 'upcoming', 'ongoing', "
            "'completed', 'cancelled')",
            name="valid_event_status"
        ),
    )

    @property
    def current_status(self):
        if self.status in ("cancelled", "draft"):
            return self.status

        now = utc_now()

        if now >= self.end_datetime:
            return "completed"

        if now >= self.start_datetime:
            return "ongoing"

        return "upcoming"

    @property
    def approved_count(self):
        return EventRegistration.query.filter_by(
            event_id=self.id,
            status="approved"
        ).count()

    @property
    def available_slots(self):
        return max(
            0, self.capacity - self.approved_count
        )

    @property
    def registration_open(self):
        return (
            self.current_status == "upcoming"
            and utc_now() < self.registration_deadline
            and self.available_slots > 0
        )


# 10. Event Skills Table
class EventSkill(db.Model):
    __tablename__ = "event_skills"

    event_id = db.Column(
        db.Integer,
        db.ForeignKey("events.id"),
        primary_key=True
    )

    skill_id = db.Column(
        db.Integer,
        db.ForeignKey("skills.id"),
        primary_key=True
    )

    event = db.relationship(
        "Event", backref="required_skills"
    )

    skill = db.relationship("Skill")


# 11. Event Registrations Table
class EventRegistration(db.Model):
    __tablename__ = "event_registrations"

    id = db.Column(db.Integer, primary_key=True)

    event_id = db.Column(
        db.Integer,
        db.ForeignKey("events.id"),
        nullable=False,
        index=True
    )

    volunteer_id = db.Column(
        db.Integer,
        db.ForeignKey("volunteers.id"),
        nullable=False,
        index=True
    )

    status = db.Column(
        db.String(20),
        default="pending",
        nullable=False
    )

    applied_at = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False
    )

    reviewed_at = db.Column(db.DateTime)

    reviewed_by = db.Column(
        db.Integer,
        db.ForeignKey("users.id")
    )

    withdrawn_at = db.Column(db.DateTime)

    remarks = db.Column(db.Text)

    event = db.relationship(
        "Event", backref="registrations"
    )

    volunteer = db.relationship(
        "Volunteer", backref="registrations"
    )

    reviewer = db.relationship("User")

    __table_args__ = (
        db.UniqueConstraint(
            "event_id", "volunteer_id",
            name="unique_event_registration"
        ),
        db.CheckConstraint(
            "status IN ('pending', 'approved', "
            "'rejected', 'withdrawn')",
            name="valid_registration_status"
        ),
    )

# 12. Attendance Table
class Attendance(db.Model):
    __tablename__ = "attendance"

    id = db.Column(db.Integer, primary_key=True)

    registration_id = db.Column(
        db.Integer,
        db.ForeignKey("event_registrations.id"),
        unique=True,
        nullable=False
    )

    status = db.Column(
        db.String(20),
        default="pending",
        nullable=False
    )

    check_in = db.Column(db.DateTime)

    check_out = db.Column(db.DateTime)

    marked_by = db.Column(
        db.Integer,
        db.ForeignKey("users.id")
    )

    remarks = db.Column(db.Text)

    created_at = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False
    )

    updated_at = db.Column(
        db.DateTime,
        default=utc_now,
        onupdate=utc_now,
        nullable=False
    )

    registration = db.relationship(
        "EventRegistration",
        backref=db.backref(
            "attendance", uselist=False
        )
    )

    marker = db.relationship("User")

    __table_args__ = (
        db.CheckConstraint(
            "status IN ('pending', 'present', 'absent')",
            name="valid_attendance_status"
        ),
        db.CheckConstraint(
            "check_out IS NULL OR "
            "(check_in IS NOT NULL AND check_out >= check_in)",
            name="valid_attendance_time"
        ),
    )

    @property
    def hours(self):
        if (
            self.status == "present"
            and self.check_in
            and self.check_out
        ):
            duration = self.check_out - self.check_in
            return round(
                max(0, duration.total_seconds() / 3600),
                2
            )

        return 0.0


# 13. Activities Table
class Activity(db.Model):
    __tablename__ = "activities"

    id = db.Column(db.Integer, primary_key=True)

    event_id = db.Column(
        db.Integer,
        db.ForeignKey("events.id"),
        unique=True,
        nullable=False
    )

    title = db.Column(
        db.String(150), nullable=False
    )

    summary = db.Column(
        db.Text, nullable=False
    )

    achievements = db.Column(db.Text)

    challenges = db.Column(db.Text)

    beneficiaries = db.Column(
        db.Integer,
        default=0,
        nullable=False
    )

    created_by = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    is_published = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False
    )

    updated_at = db.Column(
        db.DateTime,
        default=utc_now,
        onupdate=utc_now,
        nullable=False
    )

    event = db.relationship(
        "Event",
        backref=db.backref(
            "activity", uselist=False
        )
    )

    creator = db.relationship("User")

    __table_args__ = (
        db.CheckConstraint(
            "beneficiaries >= 0",
            name="valid_beneficiary_count"
        ),
    )


# 14. Activity Images Table
class ActivityImage(db.Model):
    __tablename__ = "activity_images"

    id = db.Column(db.Integer, primary_key=True)

    activity_id = db.Column(
        db.Integer,
        db.ForeignKey("activities.id"),
        nullable=False
    )

    image_path = db.Column(
        db.String(255),
        nullable=False
    )

    caption = db.Column(db.String(255))

    uploaded_at = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False
    )

    activity = db.relationship(
        "Activity",
        backref="images"
    )

import uuid


# 15. Notifications Table
class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    event_id = db.Column(
        db.Integer,
        db.ForeignKey("events.id")
    )

    title = db.Column(
        db.String(150), nullable=False
    )

    message = db.Column(
        db.Text, nullable=False
    )

    notification_type = db.Column(
        db.String(50),
        default="general",
        nullable=False
    )

    is_read = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False,
        index=True
    )

    read_at = db.Column(db.DateTime)

    user = db.relationship(
        "User", backref="notifications"
    )

    event = db.relationship("Event")


# 16. Certificates Table
class Certificate(db.Model):
    __tablename__ = "certificates"

    id = db.Column(db.Integer, primary_key=True)

    attendance_id = db.Column(
        db.Integer,
        db.ForeignKey("attendance.id"),
        unique=True,
        nullable=False
    )

    certificate_number = db.Column(
        db.String(50),
        unique=True,
        nullable=False,
        default=lambda: "VC-" + uuid.uuid4().hex.upper()
    )

    volunteer_name = db.Column(
        db.String(100), nullable=False
    )

    event_name = db.Column(
        db.String(150), nullable=False
    )

    event_date = db.Column(
        db.Date, nullable=False
    )

    volunteering_hours = db.Column(
        db.Float, nullable=False
    )

    file_path = db.Column(db.String(255))

    issued_at = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False
    )

    is_valid = db.Column(
        db.Boolean,
        default=True,
        nullable=False
    )

    attendance = db.relationship(
        "Attendance",
        backref=db.backref(
            "certificate", uselist=False
        )
    )

    __table_args__ = (
        db.CheckConstraint(
            "volunteering_hours > 0",
            name="valid_certificate_hours"
        ),
    )


# 17. Feedback Table
class Feedback(db.Model):
    __tablename__ = "feedback"

    id = db.Column(db.Integer, primary_key=True)

    registration_id = db.Column(
        db.Integer,
        db.ForeignKey("event_registrations.id"),
        unique=True,
        nullable=False
    )

    rating = db.Column(
        db.Integer, nullable=False
    )

    comments = db.Column(db.Text)

    created_at = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False
    )

    updated_at = db.Column(
        db.DateTime,
        default=utc_now,
        onupdate=utc_now,
        nullable=False
    )

    registration = db.relationship(
        "EventRegistration",
        backref=db.backref(
            "feedback", uselist=False
        )
    )

    __table_args__ = (
        db.CheckConstraint(
            "rating BETWEEN 1 AND 5",
            name="valid_feedback_rating"
        ),
    )


# 18. Audit Logs Table
class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id")
    )

    action = db.Column(
        db.String(100), nullable=False
    )

    entity_type = db.Column(
        db.String(50), nullable=False
    )

    entity_id = db.Column(db.Integer)

    details = db.Column(db.Text)

    created_at = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False,
        index=True
    )

    user = db.relationship(
        "User", backref="audit_logs"
    )


# 19. NGO Settings Table
class NGOSetting(db.Model):
    __tablename__ = "ngo_settings"

    id = db.Column(db.Integer, primary_key=True)

    ngo_name = db.Column(
        db.String(150),
        default="VolunteerConnect",
        nullable=False
    )

    tagline = db.Column(
        db.String(255),
        default="Together, we make a difference."
    )

    about = db.Column(db.Text)

    mission = db.Column(db.Text)

    vision = db.Column(db.Text)

    email = db.Column(db.String(150))

    phone = db.Column(db.String(20))

    address = db.Column(db.Text)

    logo = db.Column(db.String(255))

    hero_image = db.Column(db.String(255))

    website_url = db.Column(db.String(255))

    facebook_url = db.Column(db.String(255))

    instagram_url = db.Column(db.String(255))

    linkedin_url = db.Column(db.String(255))

    updated_at = db.Column(
        db.DateTime,
        default=utc_now,
        onupdate=utc_now,
        nullable=False
    )

    __table_args__ = (
        db.CheckConstraint(
            "id = 1",
            name="single_ngo_settings"
        ),
    )



# Each NGO account owns its own profile; Event.created_by is its ownership key.
class NGOProfile(db.Model):
    __tablename__ = "ngo_profiles"
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), primary_key=True)
    ngo_name = db.Column(db.String(150), nullable=False)
    registration_number = db.Column(db.String(100), unique=True)
    tagline = db.Column(db.String(255))
    about = db.Column(db.Text)
    mission = db.Column(db.Text)
    vision = db.Column(db.Text)
    email = db.Column(db.String(150))
    phone = db.Column(db.String(20))
    address = db.Column(db.Text)
    logo = db.Column(db.String(255))
    hero_image = db.Column(db.String(255))
    website_url = db.Column(db.String(255))
    facebook_url = db.Column(db.String(255))
    instagram_url = db.Column(db.String(255))
    linkedin_url = db.Column(db.String(255))
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)
    user = db.relationship("User", backref=db.backref("ngo_profile", uselist=False))

class NGOVolunteerBlock(db.Model):
    __tablename__ = "ngo_volunteer_blocks"
    ngo_id = db.Column(db.Integer, db.ForeignKey("users.id"), primary_key=True)
    volunteer_id = db.Column(db.Integer, db.ForeignKey("volunteers.id"), primary_key=True)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)
