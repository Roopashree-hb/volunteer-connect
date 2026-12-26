# VolunteerConnect: NGO Volunteer Management System
## Abstract
VolunteerConnect is a browser-based information system that centralizes NGO
volunteer registration, event scheduling, attendance and activity reporting. It
supports two roles, a public landing page, role-specific portals, transactional
application approvals, time-aware event listings, calculated hours, analytics,
notifications, certificates and feedback. SQLite stores normalized records.
The system is designed for local multi-NGO use and can be deployed with further
production hardening.

## Problem statement
Manual volunteer records and spreadsheets create duplicated entries, outdated event
lists, scheduling conflicts and inconsistent reporting. The proposed system
provides a centralized, validated workflow to connect volunteers and NGO administrators.

## Objectives
- Register and manage volunteers and their skills, interests and availability.
- Schedule events, enforce deadlines and capacity, archive past events automatically.
- Track applications and approvals with role-based access.
- Record attendance, calculate hours and generate activity and impact reports.
- Provide notifications, certificates, feedback and administrative audit history.

## Scope and requirements
See REQUIREMENTS.md for original detailed specifications and IMPLEMENTATION_STATUS.md
for coverage and limitations. Mandatory requirements are the four modules above.
Nonfunctional requirements: usability, data integrity, authentication, access
control, CSRF protection, secure uploads, consistent timezone handling, exports and
responsive layouts.

## Architecture
Browser (HTML, Bootstrap, CSS, JS) sends GET/POST requests to Flask routes.
Service functions enforce role checks, validate timestamps, serialize approval
writes, and process image uploads. SQLAlchemy maps models to SQLite; Alembic
manages migrations. Chart.js renders report charts, ReportLab renders PDF exports.
Flask-Login handles sessions and Flask-WTF validates CSRF tokens.

## Functional workflow
Volunteer registration → login → select event → apply → admin reviews →
attendance recorded → event completes → certificate and feedback → impact reports.
The event is never deleted automatically; it moves logically into past events.
A draft without any applications or activities may be deleted. Cancelled events
retain their history. Attendance hours = (checkout - checkin) in seconds / 3600,
rounded to two decimals. Attendance rate = present / (present + absent) × 100;
pending and cancelled records are excluded.

## Database
21 application tables are in models.py and database/schema.sql. Alembic tracks
the five migration revisions in an additional internal table. See DIAGRAMS.md for
entity relationships and data-flow diagrams.

## Testing
Automated tests use isolated databases. Tests cover authentication, validation,
photo handling, access control, application capacity, overlap, lifecycle, reminders,
attendance and automatic hours, reports, certificates and feedback. See TEST_RESULTS.md
for actual run and tests still requiring manual verification on the student's Mac.

## Limitations and future work
The application supports independently registered NGO accounts with organization-scoped records. Registration details are self-declared. SQLite is appropriate for a local
college demonstration; very large simultaneous usage may warrant a server database.
Maintenance runs at page requests or via scheduled CLI. Signed QR attendance is supported; leaderboards, recommendations and dark mode are future enhancements. Production
hosting requires TLS, updated software and operational security controls.

## Conclusion
VolunteerConnect integrates the four mandatory project requirements into a single
data-driven website, with a consistent event lifecycle and traceable volunteer
participation. It reduces manual record duplication and simplifies reporting.
