# VolunteerConnect — NGO Volunteer Management System

This is an upgraded copy of your original Flask/SQLite project, with the original
19 original tables, seed script and four original Alembic revisions preserved. A fifth migration adds two NGO-specific tables. It includes
the public site, registration, admin and volunteer portals and all four required
project modules. No private database, secret key, credentials, or uploads are in
this package.

## Install into your existing Mac project (recommended)

1. Stop Flask in VS Code with Control+C. Close any other process writing your database.
2. Extract VolunteerConnect_NGO_QR.zip in Downloads.
3. Open Terminal. Run (adjust paths if your folders are elsewhere):

```bash
python3 ~/Downloads/VolunteerConnect_NGO_QR/install_upgrade.py ~/Desktop/VolunteerConnect
cd ~/Desktop/VolunteerConnect
source venv/bin/activate
flask --app app db upgrade
python app.py
```

The installer makes a timestamped sibling backup including your .env, database,
uploads and original source. It checks the expected database revision and integrity
first. It never copies the new source over .env, instance/, venv/ or static/uploads/.
It does not delete any files. The new migration adds NGO profiles and per-NGO volunteer restrictions, assigning existing admin users profiles from the original NGO settings. Existing events already have an owner, so no existing event rows are rewritten. Run db upgrade before starting Flask.

Open http://127.0.0.1:5001. Choose NGO on the login page and use your existing admin email/password. Volunteers select Volunteer.
Do not run db init or delete your original database.

If you already have the packages installed, no pip install is needed. If a dependency
is missing, run python -m pip install -r requirements.txt in the venv.

### If installation fails

The installer prints the backup folder path. To recover, stop Flask and keep both
folders; rename the upgraded folder, copy the backed-up source and database into a
new VolunteerConnect folder, and reuse/recreate the virtual environment. The backup
also includes database_snapshot.db made using SQLite's backup API. Never replace
a live database or mix its WAL files with a different database. To restore just
source, copy only app.py, config.py, models.py, routes/, services/, templates/,
static/css/, static/js/ from the backup (not .env or instance/).

If your database name, location or migration revision differs, the installer stops
rather than guessing. Make a consistent backup and merge code manually only after
checking the actual schema. Your original source ZIP contained no private data;
the cloud tests could not read your real database.

## Fresh installation (only if you want a new separate demo database)

Use a different empty folder. Python 3.9 is supported by the pinned dependencies
from your original project, but Python 3.9 is end-of-life; use a supported Python
version for a public deployment. Generate your own secret; never share it.

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
# Set SECRET_KEY in .env to the generated value.
flask --app app db upgrade
python seed.py
python app.py
```

## Demo workflow

1. Open /register, create a volunteer with skills, interests and availability.
2. Log out and log in as the administrator. Use Events → Create event.
3. Set registration deadline before start, future start/end, capacity and category.
4. Log in as volunteer and apply. Admin approves in Applications.
5. On or after the event start, admin records present/absent, check-in and check-out.
   Actual times must be within the event and not in the future.
6. After event end it goes to Past events, with registration closed.
7. Eligible attendance generates a certificate. The volunteer can download it
   and leave one feedback entry.
8. Admin creates an Activity report, adds achievements, challenges, beneficiary
   count and photos, publishes to homepage gallery, then downloads Reports.
9. Try wrong passwords, unauthorized routes, duplicate applications, full capacity,
   cancelled events, overlapping events and date filters using the test checklist.

For testing a completed event without waiting, use a separate test DB and the
automated tests. Do not modify live data just to simulate time.

## Automatic lifecycle

All persisted event timestamps are UTC; local form inputs and output use
APP_TIMEZONE (Asia/Kolkata by default). Upcoming is strictly before start;
ongoing is start <= now < end; completed is now >= end. Drafts and cancelled
events never become public upcoming events. Completed records are archived
logically, not deleted. Public list pages refresh periodically while visible;
the server recomputes statuses and checks deadlines on every relevant action.
Upcoming uses nearest start first, recently added uses creation time newest first,
past uses most recent end first. Registration/notification/activity lists are
newest first. SQLite BEGIN IMMEDIATE serializes approvals before capacity and
overlap checks. Pending applications don't consume approved slots.

Reminders and eligible certificates are synchronized on normal page requests and
on explicit maintenance commands. For an always-on deployment, schedule
`flask --app app maintain` every few minutes with cron or a scheduler. No process
runs while your Mac/server is off. Reminder is in-app, not SMS/email. Changing
attendance invalidates or updates certificates; PDFs are generated on download.

## Automated tests

```bash
python -m pytest -q
flask --app app db current
flask --app app db check
```

Tests explicitly create isolated temporary SQLite databases; they do NOT reset
or migrate your existing database. See documentation/TEST_RESULTS.md.
The original migrations are included, and database/schema.sql is retained.

## Production notes / design decisions

- Multi-NGO website with two roles, Flask and SQLite. New NGO registrations receive only organization-scoped access; public NGO details are self-declared.
- Existing Bootstrap and Chart.js CDN links require internet for full styling/charts.
- Public event and activity photos are sanitized JPEGs; personal profile photos
  are private, served only to their owner or admin. Only upload photos you have permission to publish.
- The 5 MB request cap applies to all photos combined; each image has a 2 MB cap.
- 24-hour in-app reminders, one application per event, one feedback per attended
  event, one availability slot per selected day, no permanent deletion of historical events.
- A registration deadline blocks new applications; admins can review pending
  requests until the event starts. Withdrawal is allowed until start.
- Public deployment needs HTTPS and secure cookies, a production WSGI server,
  durable backup/monitoring, updated packages, and a shared rate-limiter (the
  local login rate limiter is in-process only). Debug is off by default.
- Public leaderboard, skill-based recommendations and dark mode remain optional and not implemented. QR attendance is now implemented.
- The academic documentation is supplied as editable text and Mermaid diagrams,
  not as a finished college-formatted report or slide deck.

## New NGO and QR workflow (version 2)
- On /login select Volunteer or NGO, then sign in. Existing administrator accounts use NGO; their original email and password remain unchanged.
- New organizations use Register NGO (official email, registration number, representative, phone, address, mission, description and optional logo). Registration is self-declared, not legally verified.
- Each NGO account owns its own events via the existing events.created_by column. Its dashboard, applications, volunteer list, attendance, reports, feedback, activity records, settings, certificates and notification delivery are organization-scoped. Public event listings span all organizations; volunteers can apply across NGOs. The NGO directory shows public profiles. Volunteer restrictions now apply only to the NGO that set them, not the person's global account.
- The NGO event must be ongoing and the volunteer's application approved. Volunteer opens Dashboard → My applications → Attendance QR. The server creates a signed 120-second personal check-in code.
- NGO opens Attendance → event → Scan QR. Use camera, upload a picture of the QR, or paste the displayed manual code. Press Record attendance.
- Volunteer refreshes the QR page to obtain a check-out code after successful check-in; NGO scans it again to record checkout. Duplicate, wrong-event, wrong-organization, forged, expired, and out-of-window scans are rejected. Existing manual attendance remains available.
- QR images use ReportLab (already in your dependencies); no new Python libraries or pip install required. Browser scanner uses native BarcodeDetector where available and jsQR CDN otherwise. Webcam access requires permission and a secure context (localhost or HTTPS). If the browser lacks camera access or the CDN is unavailable, copy/paste the manual code to test the same server-side operation. A QR code may be relayed within its short validity: staff must check the person's identity. Localhost on your Mac is NOT accessible from a phone by default; use two browser profiles on your Mac or deploy to HTTPS for cross-device use.
- The schema now has 21 application tables plus Alembic version. The migration is additive; restoring the timestamped pre-upgrade backup is the safe rollback.

## Render free demo deployment

Connect the GitHub repository to Render as a Python Web Service (or use the
included render.yaml Blueprint). Use free instance type, Build Command
`pip install -r requirements-render.txt` and Start Command
`bash start_render.sh`. Set SECRET_KEY to a new randomly generated value,
APP_TIMEZONE to Asia/Kolkata, SESSION_COOKIE_SECURE to 1, and PYTHON_VERSION
to 3.12.12. Do not upload a personal .env or database. The startup script
runs migrations and seeds reference data; register fresh NGO and volunteer
accounts through the website. Flask's existing local installation is unaffected.

IMPORTANT: Render free services have ephemeral filesystems. SQLite rows and
uploaded images can disappear after a restart or idle spin-down. This is for
a short-lived demonstration only. For lasting SQLite data, choose a host with
persistent storage, such as PythonAnywhere, or obtain approval for a paid
Render disk and configure both database and upload directories on that disk.
No personal database is transferred. Do not enter real personal information
into the public demo.
