
from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash
)

from flask_login import (
    login_user, logout_user,
    login_required, current_user
)

from models import User, NGOProfile
from collections import OrderedDict
from threading import Lock
from time import monotonic
_attempts=OrderedDict()
_attempt_lock=Lock()

def allow_attempt(key):
    with _attempt_lock:
        now=monotonic()
        times=[t for t in _attempts.get(key,[]) if now-t<300]
        if len(times)>=10: return False
        times.append(now); _attempts[key]=times; _attempts.move_to_end(key)
        if len(_attempts)>2000: _attempts.popitem(last=False)
        return True


from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from models import (
    db,
    Volunteer,
    Skill,
    Interest,
    VolunteerSkill,
    VolunteerInterest,
    Availability
)

from services.validations import (
    validate_full_name,
    validate_email_address,
    validate_phone,
    validate_password,
    validate_date_of_birth,
    validate_address,
    validate_availability
)

from services.uploads import (
    save_profile_photo,
    delete_profile_photo
)


auth = Blueprint("auth", __name__)


@auth.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get(
            "password", ""
        )
        selected_role = request.form.get("role")

        if not email or not password:
            flash(
                "Please enter your email and password.",
                "danger"
            )
            return render_template("auth/login.html", selected_role=request.form.get("role", request.args.get("role", "volunteer")))

        if not allow_attempt(request.remote_addr or "local"):
            flash("Too many sign-in attempts. Please wait five minutes.","warning")
            return render_template("auth/login.html", selected_role=request.form.get("role", request.args.get("role", "volunteer"))),429
        normalized,error=validate_email_address(email)
        if not error: email=normalized
        user = User.query.filter_by(
            email=email
        ).first()

        if (
            not user
            or not user.check_password(password)
            or not user.is_active
            or selected_role not in ("volunteer", "ngo")
            or user.role != ("admin" if selected_role == "ngo" else "volunteer")
        ):
            flash(
                "Invalid login credentials, incorrect account type, or inactive account.",
                "danger"
            )
            return render_template("auth/login.html", selected_role=request.form.get("role", request.args.get("role", "volunteer")))

        with _attempt_lock: _attempts.pop(request.remote_addr or "local",None)
        login_user(user)

        flash(
            f"Welcome back, {user.full_name}!",
            "success"
        )

        return redirect(url_for("dashboard"))

    return render_template("auth/login.html", selected_role=request.form.get("role", request.args.get("role", "volunteer")))


@auth.route("/logout", methods=["POST"])
@login_required
def logout():

    logout_user()

    flash(
        "You have been logged out successfully.",
        "success"
    )

    return redirect(url_for("auth.login"))

DAYS = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday"
]


@auth.route("/register", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    skills = Skill.query.order_by(Skill.name).all()

    interests = Interest.query.order_by(
        Interest.name
    ).all()

    def show_form():
        return render_template(
            "auth/register.html",
            skills=skills,
            interests=interests,
            days=DAYS
        )

    if request.method == "POST":

        full_name = request.form.get(
            "full_name", ""
        ).strip()

        email = request.form.get(
            "email", ""
        ).strip()

        phone = request.form.get(
            "phone", ""
        ).strip()

        password = request.form.get(
            "password", ""
        )

        confirm_password = request.form.get(
            "confirm_password", ""
        )

        dob = request.form.get(
            "date_of_birth", ""
        )

        address = request.form.get(
            "address", ""
        ).strip()

        selected_skills = request.form.getlist(
            "skills"
        )

        selected_interests = request.form.getlist(
            "interests"
        )

        selected_days = request.form.getlist(
            "availability_days"
        )

        errors = []

        # Validate full name
        error = validate_full_name(full_name)

        if error:
            errors.append(error)

        # Validate email
        email, error = validate_email_address(email)

        if error:
            errors.append(error)

        elif User.query.filter_by(email=email).first():
            errors.append(
                "An account with this email already exists."
            )

        # Validate phone number
        error = validate_phone(phone)

        if error:
            errors.append(error)

        # Validate password
        error = validate_password(
            password,
            confirm_password
        )

        if error:
            errors.append(error)

        # Validate date of birth
        birth_date, error = validate_date_of_birth(dob)

        if error:
            errors.append(error)

        # Validate address
        error = validate_address(address)

        if error:
            errors.append(error)

        # Validate skills
        valid_skill_ids = {
            str(skill.id) for skill in skills
        }

        selected_skills = set(selected_skills)

        if not selected_skills:
            errors.append(
                "Please select at least one skill."
            )

        elif not selected_skills.issubset(valid_skill_ids):
            errors.append("Invalid skill selection.")

        # Validate interests
        valid_interest_ids = {
            str(interest.id) for interest in interests
        }

        selected_interests = set(selected_interests)

        if not selected_interests:
            errors.append(
                "Please select at least one interest."
            )

        elif not selected_interests.issubset(
            valid_interest_ids
        ):
            errors.append("Invalid interest selection.")

        # Validate availability
        availability_records = []

        if not selected_days:
            errors.append(
                "Please select at least one available day."
            )

        for day in set(selected_days):

            start = request.form.get(
                f"start_{day}", ""
            )

            end = request.form.get(
                f"end_{day}", ""
            )

            start_time, end_time, error = (
                validate_availability(
                    day,
                    start,
                    end
                )
            )

            if error:
                errors.append(f"{day}: {error}")

            else:
                availability_records.append(
                    (day, start_time, end_time)
                )

        # Display validation errors
        if errors:

            for error in errors:
                flash(error, "danger")

            return show_form()

        # Process optional profile photo
        photo = request.files.get("profile_photo")

        photo_filename, error = save_profile_photo(photo)

        if error:
            flash(error, "danger")
            return show_form()

        try:

            # Create user account
            user = User(
                full_name=full_name,
                email=email,
                role="volunteer",
                active=True
            )

            user.set_password(password)

            db.session.add(user)
            db.session.flush()

            # Create volunteer profile
            volunteer = Volunteer(
                user_id=user.id,
                phone=phone,
                date_of_birth=birth_date,
                address=address,
                profile_photo=photo_filename
            )

            db.session.add(volunteer)
            db.session.flush()

            # Save volunteer skills
            for skill_id in selected_skills:

                db.session.add(
                    VolunteerSkill(
                        volunteer_id=volunteer.id,
                        skill_id=int(skill_id)
                    )
                )

            # Save volunteer interests
            for interest_id in selected_interests:

                db.session.add(
                    VolunteerInterest(
                        volunteer_id=volunteer.id,
                        interest_id=int(interest_id)
                    )
                )

            # Save volunteer availability
            for day, start_time, end_time in (
                availability_records
            ):

                db.session.add(
                    Availability(
                        volunteer_id=volunteer.id,
                        day=day,
                        start_time=start_time,
                        end_time=end_time
                    )
                )

            # Save all records together
            db.session.commit()

        except IntegrityError:

            db.session.rollback()

            delete_profile_photo(photo_filename)

            flash(
                "Registration could not be completed. "
                "Please check your details or use another email.",
                "danger"
            )

            return show_form()

        except SQLAlchemyError:

            db.session.rollback()

            delete_profile_photo(photo_filename)

            flash(
                "A database error occurred. Please try again.",
                "danger"
            )

            return show_form()

        # Automatically log in the new volunteer
        login_user(user)

        flash(
            f"Welcome to VolunteerConnect, {full_name}! "
            "Your registration was successful.",
            "success"
        )

        return redirect(url_for("dashboard"))

    return show_form()

@auth.route("/register/ngo", methods=["GET","POST"])
def register_ngo():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method=="GET":
        return render_template("auth/register_ngo.html")
    from services.common import field
    from services.uploads import save_event_image, delete_event_image
    logo=None
    try:
        name=field("representative",100)
        err=validate_full_name(name)
        if err: raise ValueError(err)
        ngo_name=field("ngo_name",150)
        number=field("registration_number",100).upper()
        email,err=validate_email_address(field("email",150))
        if err: raise ValueError(err)
        phone=field("phone",20)
        err=validate_phone(phone)
        if err: raise ValueError(err)
        address=field("address",500)
        mission=field("mission",5000); about=field("about",5000)
        password=request.form.get("password","")
        err=validate_password(password,request.form.get("confirm_password",""))
        if err: raise ValueError(err)
        if User.query.filter_by(email=email).first(): raise ValueError("Email already registered.")
        if NGOProfile.query.filter_by(registration_number=number).first(): raise ValueError("NGO registration number already registered.")
        logo,err=save_event_image(request.files.get("logo"))
        if err: raise ValueError(err)
        u=User(full_name=name,email=email,role="admin",active=True); u.set_password(password)
        db.session.add(u);db.session.flush()
        db.session.add(NGOProfile(user_id=u.id,ngo_name=ngo_name,registration_number=number,email=email,phone=phone,address=address,mission=mission,about=about,logo=logo))
        db.session.commit()
        flash("NGO account created. Log in as NGO to manage your organization.","success")
        return redirect(url_for("auth.login",role="ngo"))
    except (ValueError,IntegrityError) as exc:
        db.session.rollback()
        delete_event_image(logo)
        flash(str(exc) if isinstance(exc,ValueError) else "Email or registration number already registered.","danger")
        return render_template("auth/register_ngo.html"),400
