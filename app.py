import os
from flask import Flask, render_template, redirect, url_for, abort, request, flash
from flask_migrate import Migrate
from flask_login import LoginManager, login_required, current_user
from flask_wtf.csrf import CSRFProtect
from config import Config
from models import *
from routes.auth import auth
from routes.admin import admin
from routes.events import events
from routes.volunteer import volunteer
from routes.attendance import attendance
from routes.reports import reports
from routes.certificates import certificates
from routes.feedback import feedback
from services.common import role_required, local_time, lock
from services.event_status import listings
from services.notifications import maintenance
from collections import Counter
from services.tenancy import own_events, own_regs, own_activities, own_volunteers

db_migrate = Migrate()
csrf = CSRFProtect()
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Please log in to continue."
login_manager.login_message_category = "warning"

@login_manager.user_loader
def load_user(user_id):
    try:
        user = db.session.get(User,int(user_id))
        return user if user and user.is_active else None
    except (ValueError,TypeError):
        return None

def create_app(overrides=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if overrides: app.config.update(overrides)
    if not app.config["SECRET_KEY"]:
        raise RuntimeError("Set SECRET_KEY in your .env file. See README.md.")
    db.init_app(app)
    db_migrate.init_app(app,db)
    csrf.init_app(app)
    login_manager.init_app(app)
    for bp in (auth,admin,events,volunteer,attendance,reports,certificates,feedback):
        app.register_blueprint(bp)
    app.add_url_rule("/",view_func=home)
    app.add_url_rule("/dashboard",view_func=dashboard)
    app.add_url_rule("/admin/dashboard",view_func=admin_dashboard)
    app.add_url_rule("/volunteer/dashboard",view_func=volunteer_dashboard)
    app.jinja_env.filters["localdt"] = lambda dt: local_time(dt).strftime("%d %b %Y, %I:%M %p") if dt else "—"
    app.jinja_env.filters["localinput"] = lambda dt: local_time(dt).strftime("%Y-%m-%dT%H:%M") if dt else ""
    @app.context_processor
    def shared():
        return dict(ngo=db.session.get(NGOSetting,1), unread=Notification.query.filter_by(user_id=current_user.id,is_read=False).count() if current_user.is_authenticated else 0)
    @app.before_request
    def update_lifecycle():
        if request.endpoint=="static" or app.config.get("SKIP_MAINTENANCE"): return
        # Run maintenance on normal GET requests, isolated from form transactions.
        if request.method=="GET":
            lock()
            maintenance()
    @app.cli.command("maintain")
    def maintain_command():
        lock(); maintenance(); print("Event statuses, reminders and certificates synchronized.")
    def render_error(err):
        db.session.rollback()
        return render_template("error.html",error=err),err.code
    for code in (400,403,404,413,500):
        app.register_error_handler(code,render_error)
    return app

def home():

    now = utc_now()

    settings = db.session.get(NGOSetting, 1)

    total_volunteers = User.query.filter_by(
        role="volunteer"
    ).count()

    completed_events = Event.query.filter(
        Event.end_datetime <= now,
        Event.status.notin_(["cancelled", "draft"])
    ).count()

    attendance_records = Attendance.query.join(EventRegistration).join(Event).filter(Attendance.status=="present", EventRegistration.status=="approved", Event.status!="cancelled").all()

    total_hours = round(
        sum(record.hours for record in attendance_records),
        2
    )

    upcoming_events = Event.query.filter(
        Event.start_datetime > now,
        Event.status.notin_(["cancelled", "draft"])
    ).order_by(
        Event.start_datetime.asc(),
        Event.id.asc()
    ).limit(6).all()

    recent_events = Event.query.filter(
        Event.start_datetime > now,
        Event.status.notin_(["cancelled", "draft"])
    ).order_by(
        Event.created_at.desc(),
        Event.id.desc()
    ).limit(6).all()

    activities = Activity.query.join(Event).filter(Activity.is_published==True, Event.status!="cancelled", Event.end_datetime<=now).order_by(
        Activity.created_at.desc()
    ).limit(6).all()

    return render_template(
        "index.html",
        settings=settings,
        total_volunteers=total_volunteers,
        completed_events=completed_events,
        total_hours=total_hours,
        upcoming_events=upcoming_events,
        recent_events=recent_events,
        activities=activities
    )




@login_required
def dashboard():
    return redirect(url_for("admin_dashboard" if current_user.role=="admin" else "volunteer_dashboard"))

@role_required("admin")
def admin_dashboard():
    regs=own_regs().order_by(EventRegistration.applied_at.desc()).limit(8).all()
    marked=Attendance.query.join(EventRegistration).join(Event).filter(Event.created_by==current_user.id,Event.status!="cancelled",EventRegistration.status=="approved",Attendance.status.in_(["present","absent"])).all()
    stats={"Volunteers":own_volunteers().count(),"Active volunteers":own_volunteers().join(User).filter(User.active==True).count(),"Events":own_events().filter(Event.status!="draft").count(),"Upcoming events":listings().filter(Event.created_by==current_user.id).count(),"Completed events":listings("past").filter(Event.created_by==current_user.id).count(),"Pending applications":own_regs().filter(EventRegistration.status=="pending").count(),"Volunteer hours":round(sum(a.hours for a in marked),2),"Attendance rate":str(round(100*sum(a.status=="present" for a in marked)/len(marked),1) if marked else 0)+"%"}
    monthly=Counter(local_time(a.registration.event.start_datetime).strftime("%Y-%m") for a in marked if a.status=="present")
    return render_template("admin/dashboard.html",stats=stats,registrations=regs,activities=own_activities().order_by(Activity.created_at.desc()).limit(5).all(),upcoming=listings().filter(Event.created_by==current_user.id).limit(5).all(),monthly=dict(sorted(monthly.items())))

@role_required("volunteer")
def volunteer_dashboard():
    regs=EventRegistration.query.filter_by(volunteer_id=current_user.volunteer.id).order_by(EventRegistration.applied_at.desc()).all()
    marked=[r.attendance for r in regs if r.status=="approved" and r.event.status!="cancelled" and r.attendance and r.attendance.status in ("present","absent")]
    upcoming=sorted([r for r in regs if r.status=="approved" and r.event.current_status=="upcoming"],key=lambda r:r.event.start_datetime)
    stats={"Events attended":sum(a.status=="present" for a in marked),"Volunteer hours":round(sum(a.hours for a in marked),2),"Upcoming events":len(upcoming),"Attendance rate":str(round(100*sum(a.status=="present" for a in marked)/len(marked),1) if marked else 0)+"%"}
    return render_template("volunteer/dashboard.html",stats=stats,upcoming=upcoming,registrations=regs[:5])

app=create_app()
if __name__=="__main__":
    app.run(debug=os.getenv("FLASK_DEBUG")=="1",port=5001)
