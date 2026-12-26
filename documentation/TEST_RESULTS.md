# Test results — 25 December 2026

Execution: isolated Linux workspace, Python 3.12, Flask 3.1.3, SQLite and original
migrations. User's Mac has Python 3.9 and original pinned dependencies; they were
not independently installed/tested on that machine.

## Automated
- Eight pytest tests passed (8 passed, 1 unrelated pytest plugin deprecation warning).
- End-to-end registration (including real PNG upload), login/logout, role denial,
  event creation, apply, duplicate prevention, approval, event past sorting,
  attendance, automatic certificate, PDF/CSV export, activities/gallery, feedback
  and notifications.
- Capacity, sorting, cancellation and ownership checks.
- CSRF rejection and inactive accounts.
- Profile edit, overlap prevention, rescheduling notification and withdrawal.
- Invalid and duplicate registration.
- Deadline closure, 24-hour reminder and no duplicate reminder.
- Simultaneous approval of two pending requests for capacity one.
- Invalid attendance timestamps and certificate invalidation after correction.
- Original four migrations successfully applied to a fresh database.
- Alembic db check: No new upgrade operations detected.
- Python compileall and Node JS syntax check successful.
- Public homepage, register, login, events, all admin menu pages and exports returned HTTP 200 using Flask test client.

## Still to verify manually
- Full browser layout/interaction on Mac at desktop and mobile widths. Headless
  Chromium could not start in the test environment because the browser binary was missing.
- Real private database after integrating source (not included in uploaded ZIP).
- User-specific NGO details and real photos; no synthetic impact statistics were added.
- External CDN access (Bootstrap/icons/Chart.js) and actual PDF appearance on Mac.
- Every UI edge case, accessibility audit, production load/security testing and deployment.

## Manual acceptance checklist
- [ ] Admin login and volunteer sign-up, duplicate email rejection, logout.
- [ ] Skills/interests/availability persist after refresh and editing.
- [ ] Photo preview, private owner/admin access, invalid image rejection.
- [ ] Admin create, draft/publish, edit, reschedule, cancel, delete unused draft.
- [ ] Nearest upcoming first, newest recent first, past event retained, deadline closed.
- [ ] Event search, category/date filters and calendar navigation.
- [ ] Approval, rejection, withdrawal, no duplicate, no overlap or capacity overflow.
- [ ] Attendance before start rejected, valid checkin/out, corrections, exports.
- [ ] Reports with each date range, charts, activity images and gallery.
- [ ] Notifications read/unread and reminders, certificate and feedback.
- [ ] Settings saved and reflected on home page, admin audit log.
- [ ] Mobile menu, all pages usable, no overflow, buttons work.
- [ ] Verify database integrity and no schema migrations pending.

Installer tested on disposable existing-project clone with original migration head:
backup created successfully; SHA-256 hashes of the existing .env and SQLite
database were unchanged after source installation.


## Version 2 upgrade verification
- 10 pytest tests passed (8 original + 2 new covering multi-NGO isolation, role mismatch, signed QR generation, QR check-in and check-out, rejection of forged/expired/duplicate and unauthorized QR scans, and NGO-specific volunteer restrictions).
- Migration from original revision 6a74f469d16d to a91f3c47b202 succeeded on a disposable database clone; db check reports no schema changes pending.
- Browser webcam/image decoding still needs manual testing on Mac; the QR SVG is generated and token submission is tested by Flask test client.
