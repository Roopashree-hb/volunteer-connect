# Implementation coverage

Version 2 adds independent NGO registration, explicit role selection, public directory, scoped ownership and signed QR check-in/out. Original detailed specification: REQUIREMENTS.md (kept intact as a baseline).
This table records source implementation, not a claim that every UI path is tested on the student's Mac.

| Requirement group | Implementation |
|---|---|
| Public site | base.html and index.html: navigation, hero, About, mission/vision, real database counts, upcoming and recently created opportunities, published activity gallery, contacts and footer. Logo, hero and contact details editable by admin. |
| Authentication | routes/auth.py: shared login, password hashes, CSRF, role-based redirects, deactivated sessions, logout, duplicate email validation, basic local login throttling. |
| Volunteer registration | Original registration template and validated transaction across user, profile, skill, interest and availability tables. Optional verified private photo. Added registration CSS and dynamic availability, date max, password feedback and preview. |
| Volunteer management | routes/volunteer.py and routes/admin.py: profile editing, photo ownership, multiple skills/interests, availability, directory filters, account activation, participation history. |
| Admin dashboard | Counts, attendance rate, pending applications, recent activities and applications, monthly participation, sidebar and report access. |
| Volunteer dashboard | Personal counts, hours, attendance rate, upcoming approved events, application and attendance history, notifications and certificates. |
| Event scheduling | routes/events.py: create/publish/draft, edit/reschedule, cancel with reason, delete unused draft, fields and skills, validated images, search, date and category filters, detail page and calendar. |
| Automatic lifecycle | services/event_status.py: dynamic status and synchronization, registration closure, nearest/most recent ordering, past archive, availability and capacity. UTC storage, local input/display, list refresh each minute when visible. |
| Applications | routes/events.py: pending/approved/rejected/withdrawn, role and ownership checks, duplicate prevention, conflict prevention, write lock before capacity approval, review/withdraw, status notifications. |
| Attendance | routes/attendance.py: event list, approved volunteer sheet, present/absent/pending, check-in/out validation, calculated hours, corrections, history, event-specific CSV/PDF. |
| Activity reports | routes/admin.py: completed activity summary, achievements, challenges, beneficiary counts, photographs, publish/unpublish, remove photos. |
| Analytics and exports | routes/reports.py: volunteer, event, attendance, hours, monthly and impact reports, date ranges, monthly/category charts, CSV and PDF. |
| Notifications | services/notifications.py and routes/volunteer.py: approvals, rejections, changes, cancellations, 24h reminders, certificates, read/unread, newest first. Maintenance CLI for scheduled runs. |
| Certificates | services/notifications.py and routes/certificates.py: eligible completed attendance, unique ID, snapshot of name/date/hours, PDF download guarded by ownership/validity, invalidate on corrected attendance. |
| Feedback | routes/feedback.py and routes/admin.py: completed participation only, one rating and comment, admin review and event average. |
| Data storage | Original 19 tables and four revisions preserved; added NGO profiles and NGO-specific volunteer restriction tables with a fifth migration. |
| Website design | Responsive forest-green and white theme, sidebar, mobile wrapping, event cards, status pills, errors, empty states, form labels, destructive confirmations. Full visual testing is pending on Mac. |
| Academic deliverables | Project report draft, Mermaid ER/DFD/use case/architecture diagrams, SQL schema, test results, viva Q&A and slide outline included. Student-specific formatting, actual screenshots and finished slide deck remain to do. |
| Optional extras | QR attendance now implemented. Volunteer leaderboard, skill-based recommendations and dark mode remain out of scope. |
| Deployment | Local run works; public hosting, TLS, secure production configuration, upgraded software and operational monitoring remain to do. |

## Decisions
- New application allowed before deadline; pending application review allowed until event start.
- Only approved applications consume available slots. Past/cancelled records remain for history.
- Check-in/out must be inside event time and not future. Pending/absent rows carry zero hours.
- Attendance and report totals exclude cancelled events. Attendance rate denominator is marked present + absent.
- 24-hour reminder is delivered in-app by maintenance, not email/SMS.
- Academic report, diagrams and slide outline are editable Markdown; verify with college formatting.
