
from getpass import getpass
from email_validator import validate_email, EmailNotValidError

from app import app
from models import (
    db,
    User,
    Skill,
    Interest,
    EventCategory,
    NGOSetting
)


SKILLS = [
    "Communication",
    "Teaching",
    "Leadership",
    "Event Management",
    "First Aid",
    "Photography",
    "Graphic Design",
    "Social Media Management",
    "Fundraising",
    "Computer Skills",
    "Data Entry",
    "Public Speaking",
    "Cooking",
    "Gardening",
    "Counselling",
    "Teamwork",
    "Content Writing",
    "Logistics",
    "Translation",
    "Other"
]


INTERESTS = [
    "Education",
    "Environment",
    "Healthcare",
    "Animal Welfare",
    "Women Empowerment",
    "Child Welfare",
    "Elderly Care",
    "Community Development",
    "Food Distribution",
    "Disaster Relief",
    "Mental Health Awareness",
    "Social Awareness",
    "Technology",
    "Fundraising",
    "Other"
]


CATEGORIES = {
    "Education": "Teaching and educational activities",
    "Environment": "Environmental conservation activities",
    "Healthcare": "Health camps and awareness programs",
    "Animal Welfare": "Animal care and rescue activities",
    "Food Distribution": "Food donation and distribution",
    "Community Service": "Community development activities",
    "Fundraising": "Fundraising and donation campaigns",
    "Social Awareness": "Public awareness campaigns",
    "Disaster Relief": "Emergency relief activities",
    "Other": "Other volunteering activities"
}


def seed_reference_data():

    for name in SKILLS:
        if not Skill.query.filter_by(name=name).first():
            db.session.add(Skill(name=name))

    for name in INTERESTS:
        if not Interest.query.filter_by(name=name).first():
            db.session.add(Interest(name=name))

    for name, description in CATEGORIES.items():
        if not EventCategory.query.filter_by(name=name).first():
            db.session.add(
                EventCategory(
                    name=name,
                    description=description
                )
            )

    if not db.session.get(NGOSetting, 1):
        settings = NGOSetting(
            id=1,
            ngo_name="VolunteerConnect",
            tagline="Together, we make a difference.",
            about=(
                "VolunteerConnect brings passionate "
                "volunteers together to support meaningful "
                "community initiatives and create positive "
                "social change."
            ),
            mission=(
                "To empower individuals through volunteering "
                "and build stronger communities."
            ),
            vision=(
                "A world where everyone has the opportunity "
                "to contribute to a better society."
            )
        )

        db.session.add(settings)

    db.session.commit()

    print("Reference data initialized successfully.")


def create_admin():

    existing_admin = User.query.filter_by(
        role="admin"
    ).first()

    if existing_admin:
        print("Administrator account already exists.")
        return

    print("\nCreate Administrator Account")

    name = input("Enter admin full name: ").strip()

    if not name or len(name) > 100:
        print("Enter a valid full name.")
        return

    email = input("Enter admin email: ").strip().lower()

    try:
        email = validate_email(
            email,
            check_deliverability=False
        ).normalized.lower()

    except EmailNotValidError as error:
        print(error)
        return

    if len(email) > 150:
        print("Email is too long.")
        return

    if User.query.filter_by(email=email).first():
        print("This email is already registered.")
        return

    password = getpass("Enter admin password: ")
    confirm = getpass("Confirm admin password: ")

    if len(password) < 12:
        print("Password must contain at least 12 characters.")
        return

    if password != confirm:
        print("Passwords do not match.")
        return

    admin = User(
        full_name=name,
        email=email,
        role="admin",
        active=True
    )

    admin.set_password(password)

    db.session.add(admin)
    db.session.flush()
    from models import NGOProfile
    legacy=db.session.get(NGOSetting,1)
    db.session.add(NGOProfile(user_id=admin.id,ngo_name=legacy.ngo_name if legacy else name,email=email))
    db.session.commit()

    print("Administrator account created successfully!")


if __name__ == "__main__":

    with app.app_context():

        try:
            seed_reference_data()
            create_admin()

            print("\n--- Database Summary ---")
            print("Users:", User.query.count())
            print("Admins:", User.query.filter_by(
                role="admin"
            ).count())
            print("Skills:", Skill.query.count())
            print("Interests:", Interest.query.count())
            print("Event Categories:", EventCategory.query.count())
            print("NGO Settings:", NGOSetting.query.count())

        except Exception:
            db.session.rollback()
            raise
