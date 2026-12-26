# Viva preparation and presentation outline

## Suggested presentation (10 slides)
1. Title: VolunteerConnect, student name and institution.
2. Problem: manual scheduling and fragmented volunteer records.
3. Objective and four mandatory requirements.
4. Architecture: browser, Flask, services, database.
5. ER diagram and 21 tables.
6. Volunteer registration and role-based access demonstration.
7. Event creation, applications, automatic lifecycle and approval validation.
8. Attendance, hour calculation, reporting and exports.
9. Test results, data integrity and limitations.
10. Conclusion, future scope, questions.

## Viva questions and concise answers
- Why SQLite? It is embedded, file-based, supports transactions and relational integrity,
  and avoids requiring a separate database server for a small NGO.
- Why SQLAlchemy? It maps Python classes to relational tables and centralizes queries.
- Why migrations? Versioned schema changes preserve existing rows across upgrades.
- Why never delete expired events? Historical participation, attendance, impact and
  certificates reference those events.
- How are event statuses updated? Compare UTC now with persisted start/end times,
  except draft/cancelled; refresh on page requests and via maintenance CLI.
- What prevents duplicate registrations? Unique constraint on event_id and volunteer_id.
- What prevents overbooking? A SQLite immediate write transaction before capacity and
  overlap checks; only approved applications occupy slots.
- What is a primary key? A unique row identifier; a foreign key links to another table.
- How are passwords protected? Werkzeug password hashing; no plaintext passwords.
- What prevents cross-role access? Flask-Login plus role_required checks on routes.
- How is CSRF prevented? Flask-WTF validates a per-session token on state-changing forms.
- How are hours computed? Actual check-out minus check-in / 3600; reject out-of-event times.
- How are reports produced? Query filtered records, aggregate counts/hours, export
  CSV and ReportLab PDF.
- How is a certificate verified? Unique ID, linked attendance and valid flag; only the
  owner or admin can download a currently eligible certificate.
- What are the limitations? Local multi-NGO platform; reminder scheduling while server
  runs, SQLite write serialization, internet for CDN, optional future enhancements.

- How does QR attendance work? A signed, expiring personal token includes the application ID and check-in/check-out phase. The NGO scanner validates ownership, approval, current event time, and duplicate scans. Manual attendance remains available.
