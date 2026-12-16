# Student Management System

[Open Student Portal](https://eduorbit-ovt5.onrender.com/) and select **Sign in** to access your dashboard.

## Project Requirements, Folder Structure and Development Roadmap

> **Master project document:** This README tracks the project purpose,
> requirements, current implementation, planned final folder structure,
> and development progress. Update the checklists whenever a feature is
> completed.

------------------------------------------------------------------------

## 1. Project Overview

The **Student Management System (SMS)** is a web-based application for
managing student information from one central dashboard.

Authorized users manage students, courses, teachers and attendance.
The dashboard shows live totals. Reports include enrollment and attendance
summaries with CSV export. Settings supports profile and password changes.

## 2. Project Objectives

-   Store student information in a structured database.
-   Provide a central dashboard with working navigation.
-   Perform Create, Read, Update, and Delete (CRUD) operations on
    student records.
-   Search student records by name, roll number, or email.
-   Display live dashboard statistics based on database records.
-   Provide a consistent, simple, and responsive user interface.
-   Develop and test one feature at a time.

## 3. Technology Stack

  -----------------------------------------------------------------------
  Technology              Purpose                 Project details
  ----------------------- ----------------------- -----------------------
  Python                  Main programming        Python 3.11
                          language                

  Django                  Backend framework,      Django 5.2
                          routing, views,         
                          database operations     

  HTML                    Web page structure and  Django templates
                          forms                   

  CSS                     Styling and page layout Static CSS

  SQLite                  Store application data  `db.sqlite3`

  PyCharm                 Development environment Windows
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 4. Final Structure

Migration contents, IDE files, caches and the virtual environment are omitted.
Shared styles live in static/css. The project uses Django's built-in User model.
The shared layout uses a locally hosted Figtree variable font (SIL OFL).
The public homepage shows original illustrations and fictional portal previews.
Opening `/` always shows the public website. Signed-in users can click EduOrbit or Dashboard to open their role-specific dashboard at `/dashboard/`.

```text
Student_Management_System/
├── accounts/
│   ├── access.py
│   ├── dashboard.py
│   ├── management_views.py
│   ├── test_roles.py
│   ├── management/commands/setup_gmail.py
│   ├── mail.py
│   ├── migrations/
│   ├── templates/
│   │   └── accounts/
│   │       ├── directory.html
│   │       ├── learner.html
│   │       ├── teacher.html
│   │       ├── login.html
│   │       ├── signup.html
│   │       ├── reset.html
│   │       ├── reset_complete.html
│   │       ├── reset_confirm.html
│   │       ├── reset_email.txt
│   │       ├── reset_sent.html
│   │       ├── reset_subject.txt
│   │       └── settings.html
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── models.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
├── attendance/
│   ├── migrations/
│   ├── templates/
│   │   └── attendance/
│   │       ├── bulk.html
│   │       ├── history.html
│   │       └── sheet.html
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── forms.py
│   ├── models.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
├── config/
│   ├── __init__.py
│   ├── asgi.py
│   ├── catalog.py
│   ├── navigation.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── courses/
│   ├── migrations/
│   ├── templates/
│   │   └── courses/
│   │       └── list.html
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── models.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
├── reports/
│   ├── migrations/
│   ├── templates/
│   │   └── reports/
│   │       └── report.html
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── models.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
├── static/
│   ├── css/
│   │   └── style.css
│   ├── fonts/
│   │   ├── figtree.woff2
│   │   └── OFL.txt
│   └── images/
│       ├── mentor.jpg
│       └── portrait.jpg
├── students/
│   ├── migrations/
│   ├── templates/
│   │   └── students/
│   │       ├── add_student.html
│   │       ├── edit_student.html
│   │       ├── home.html
│   │       ├── student_detail.html
│   │       └── student_list.html
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── forms.py
│   ├── models.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
├── teachers/
│   ├── migrations/
│   ├── templates/
│   │   └── teachers/
│   │       └── list.html
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── models.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
├── templates/
│   ├── base.html
│   ├── collage.html
│   ├── confirm.html
│   ├── filters.html
│   └── record_form.html
├── README_Student_Management_System.md
├── browser_check.cjs
├── browser_check.py
├── db.sqlite3
├── manage.py
└── requirements.txt
```

## 5. Functional Requirements

### 5.1 Dashboard

-   Display the total number of students using actual database data.
-   Display useful statistics such as course count and gender counts.
-   Make dashboard cards and sidebar menu items clickable where a
    working page exists.
-   Highlight the currently selected navigation item.
-   Do not leave non-functional links in the interface. A module that is
    not developed yet should be marked as **Coming Soon** or temporarily
    disabled.

### 5.2 Add Student

The form should collect: - Student name - Roll number - Email - Phone
number - Course - Gender - Address

Requirements: - Required fields must be validated. - Roll number must be
unique. - Student email is optional and must be unique when supplied. - Show clear success or error
messages. - Save valid records to the database.

### 5.3 View Students

-   Display all saved students from the database in a table.
-   Show name, roll number, email, phone, course, and gender.
-   Provide Edit and Delete actions for each student.
-   Show a helpful message if there are no student records.

### 5.4 Search Students

-   Search by student name, roll number, or email.
-   Show matching records.
-   Provide a way to clear the search.
-   Show a message when no matching record is found.

### 5.5 Edit Student

-   Open the selected student's existing details in an edit form.
-   Allow the user to update student information.
-   Validate updated values.
-   Prevent duplicate roll numbers and emails belonging to other
    students.
-   Save changes and return to the student list with a success message.

### 5.6 Delete Student

-   Identify the selected student record.
-   Ask the user to confirm before deletion.
-   Use a POST request for deletion rather than deleting through a
    simple GET link.
-   Show a success message after deletion.
-   Refresh the list so the deleted record no longer appears.

### 5.7 Teachers Module

-   Add, view, edit, delete, and search teacher records.

### 5.8 Courses Module

-   Add, view, edit, and delete courses.
-   Connect students with courses.
-   Avoid duplicate course records where appropriate.

### 5.9 Attendance Module

-   Mark student attendance by date.
-   Store attendance status.
-   View attendance history.
-   Calculate attendance summaries.

### 5.10 Reports Module

-   Show student totals and course-wise counts.
-   Show attendance summaries.
-   Provide filters and export options if required.

### 5.11 Settings Module

-   Add application and profile settings that have a clearly defined
    purpose.
-   Do not display settings controls that do not work.

### 5.12 Authentication and Authorization

-   Provide login and logout.
-   Protect management pages from unauthenticated access.
-   Restrict create, update, and delete operations to authorized users.

------------------------------------------------------------------------

## 6. Non-Functional Requirements

-   **Usability:** Navigation, labels, forms, and buttons should be
    clear.
-   **Reliability:** Invalid or duplicate data must not be saved.
-   **Security:** Use Django CSRF protection, validation,
    authentication, and permission checks.
-   **Data integrity:** Keep roll numbers and emails unique.
-   **Maintainability:** Keep models, views, URLs, templates, and CSS
    organized.
-   **Responsive design:** Pages should remain usable on desktop and
    mobile screens.
-   **Consistency:** Use a common design across all pages.

------------------------------------------------------------------------

## 7. Step-by-Step Development Roadmap

Complete each phase and test it before moving to the next phase.

### Phase 1: Project Foundation

-   [x] Create the Django project.
-   [x] Create the `students` app.
-   [x] Register the app in Django settings.
-   [x] Configure project and app URLs.
-   [x] Run the development server and open the website.

### Phase 2: Student Database

-   [x] Create the Student model.
-   [x] Add student fields and uniqueness constraints.
-   [x] Run migrations.
-   [x] Register Student in Django Admin.
-   [x] Verify student records in Admin.

### Phase 3: Student CRUD Operations

-   [x] Create the Add Student form.
-   [x] Save student data to the database.
-   [x] Create the Student List page.
-   [x] Create the Edit Student page and update records.
-   [x] Add basic Delete functionality.
-   [x] Improve deletion to use a POST form with confirmation.
-   [x] Test add, view, edit, and delete with multiple records.

### Phase 4: Search and Validation

-   [x] Search by name.
-   [x] Search by roll number.
-   [x] Search by email.
-   [x] Show a clear no-results message.
-   [x] Improve duplicate-field validation during editing.
-   [x] Test empty, invalid, and duplicate input.

### Phase 5: Dashboard and Navigation

-   [x] Connect the Dashboard sidebar item.
-   [x] Connect the Students sidebar item to the real student list.
-   [x] Connect Add New Student to the registration form.
-   [x] Replace sample Total Students with the real database count.
-   [x] Replace other sample statistics with real calculations or remove
    them until implemented.
-   [x] Connect every implemented dashboard card and menu item to its
    correct page.
-   [x] Mark unfinished modules as Coming Soon or temporarily disable
    them.
-   [x] Verify every visible link and button.

### Phase 6: User Interface and Responsive Design

-   [x] Make dashboard, forms, and tables visually consistent.
-   [x] Style buttons, alerts, search fields, and tables.
-   [x] Show the active sidebar item.
-   [x] Add success and error messages.
-   [x] Check layout on desktop and mobile screen sizes.

### Phase 7: Authentication and Permissions

-   [x] Add login page.
-   [x] Add logout.
-   [x] Protect student management pages.
-   [x] Restrict sensitive actions to authorized users.
-   [x] Test access while logged in and logged out.

### Phase 8: Additional Modules

-   [x] Course CRUD, duplicate validation and student enrollment.
-   [x] Teacher CRUD and search by name, email or subject.
-   [x] Date-wise attendance, corrections, history and summaries.
-   [x] Student, course and attendance reports with filters and CSV export.
-   [x] Profile settings and password change.

### Phase 9: Testing and Finalization

-   [x] Test every page, link, form, and button.
-   [x] Test add, view, search, edit, and delete from the website.
-   [x] Test duplicate roll number and email.
-   [x] Test invalid IDs and missing records.
-   [x] Test empty search results.
-   [x] Check that dashboard statistics update after adding or deleting
    students.
-   [x] Fix errors and remove unused code.
-   [x] Write setup instructions in this README.

------------------------------------------------------------------------

### Phase 10: Role-based login

- [x] School-issued accounts, first-login password change and role-based permissions.
- [x] Restrict attendance writes to assigned teachers and principals.
- [x] Scope attendance, reports and CSV to linked students.

### Phase 11: School isolation

- [x] School-specific records, identifiers, dashboards, filters and reports.

### Phase 12: Principal dashboard

- [x] School totals, account creation, assignment management and activation.

### Phase 13: Teacher dashboard

- [x] Assigned classes, rosters and class reports.

### Phase 14: Class attendance

- [x] Date and class selection, bulk marking and corrections.

### Phase 15: Student dashboard

- [x] Own calendar, recorded attendance percentage and read-only reports.

### Phase 16: Parent dashboard

- [x] Switch between linked children and open their attendance and reports.

### Role-specific portal and attendance sheet

- [x] Open the signed-in user's dashboard after login. Show the active role
  and username. Issuing an account keeps the administrator signed in.
- [x] Group enrollment and today's attendance by class and optional section.
  Existing class names remain unchanged. Set sections in Add or Edit Student.
- [x] Administrators can open the full monthly attendance sheet or filter
  by class and section, including students without marks, and export CSV.
  The sheet uses current enrollment. A dash means no mark was recorded.
  Teacher assignments still apply to the entire class, including its sections.

### Future modules

- [ ] Phase 17 — Exams and results
- [ ] Phase 18 — Study material and homework
- [ ] Phase 19 — Fees
- [ ] Phase 20 — Notifications and deployment checks

## 8. Acceptance Checklist

The project will be considered complete when:

-   [x] The dashboard opens without errors.
-   [x] Every visible navigation option works or is clearly marked
    Coming Soon.
-   [x] A user can add a student from the website.
-   [x] The student list displays records stored in the database.
-   [x] Search works by name, roll number, and email.
-   [x] Edit updates the correct student's record.
-   [x] Delete asks for confirmation and removes the correct record.
-   [x] Dashboard statistics show actual database values.
-   [x] Duplicate roll numbers and emails are rejected with clear
    messages.
-   [x] Login and access permissions work.
-   [x] All implemented modules have been tested.

------------------------------------------------------------------------

## 9. Verification snapshot

Phases 1–16 were implemented locally. Django checks passed, no model
changes were pending, and 30 Django tests passed. A separate Chrome test
exercised the main workflows with a temporary database and checked page
width at 375 and 1366 pixels. These checks cover local development only.

## 10. Development Guidelines

1.  Work on one feature at a time.
2.  Test each feature before starting the next one.
3.  Prefer small changes to existing code instead of replacing complete
    files unnecessarily.
4.  For every code change, specify the exact file and exact function,
    block, or location to update.
5.  Provide only the new or modified code snippet when possible.
6.  Explain what the code does in simple language.
7.  Do not add non-functional links or buttons.
8.  Keep a working checkpoint before major changes.
9.  Update this README checklist when a phase or feature is completed.
10. Keep the Current Structure section updated until the project is
    complete.

## 11. Local setup on Windows

From the project root, create a virtual environment if needed.

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python manage.py migrate
```

For a fresh database, create an administrator with
`.venv\Scripts\python manage.py createsuperuser`. An existing administrator
can sign in directly. Back up an existing database before migrating.
Migration students.0002 converts course text into linked Course records.

```powershell
.venv\Scripts\python manage.py runserver
```

For local testing, open [the local portal](http://127.0.0.1:8000/) while the development server is running.
On Add or Edit Student, type a course or school class or choose a suggestion.
Users with the add course permission can create a class by saving a student.
Student email can be left blank.
Phone numbers accept 7–15 digits and an optional leading plus.
The attendance date defaults to the current day in Asia/Kolkata.
Deleting a student removes their attendance. Reassign students before deleting a course.

### Dashboard backups

After applying migrations, sign in as a superuser and open **Dashboard →
School management → Backup & Recovery**. Principals and other roles cannot
open the page. Backups include all schools and account password hashes.

1. Enter your current login password and a different backup passphrase
   (16+ characters) twice. Click **Create encrypted backup**.
2. Download the latest archive or select an earlier download from the
   history. Store a separate copy privately. Website backups use space in
   the same database as the school records and are retained until removed
   by the database operator. They cannot protect against loss of that
   database without a separate copy. No automatic backups are scheduled.
3. Select a saved entry or upload a trusted .eduorbit file, including one
   created by the offline tool. Enter the administrator password and the
   archive passphrase. Preview shows counts and up to 50 student rows.
   A preview does not verify the entire database can be restored.
4. Confirm the privacy warning and choose **Restore SQLite copy** to download
   a separate, unencrypted database. Protect this file and remove it after
   review. No existing records are replaced.
5. Optional PostgreSQL recovery requires a separate empty project. Configure
   BACKUP_RESTORE_URL privately on the server with that project's session
   pooler URI. Never use the live URL. The additional restore button appears
   only when configured. Check the destination after the operation, remove
   the variable and verify the data before manually switching databases.
   If the process times out, inspect the target before attempting another
   restore. Use a fresh destination if partially initialized.

Web limits are 5 MiB encrypted and 16 MiB expanded. For larger datasets or
a website outage, use the offline instructions below. Neither the backup
history nor existing archives are included in new snapshots.

### Encrypted school backups

Run from the project root on a trusted computer with the virtual environment
active. Keep the code version used to create each archive. This manual tool
does not run on Render or schedule automatic backups.

```powershell
python -m pip install -r requirements-backup.txt
python school_backup.py backup --supabase
```

Paste the complete Supabase PostgreSQL session pooler URI (port 5432,
password URL-encoded) at the hidden prompt. Use a unique passphrase of at
least 16 characters and store it separately in a password manager. Losing it
makes the backup unusable. For a local-only snapshot omit --supabase.

Each archive is encrypted with AES-GCM and a scrypt-derived key. Before
writing it, the tool decrypts the data and restores it into an isolated
in-memory SQLite database, checking foreign keys and model counts. The
whole dataset must fit in memory. Copy the encrypted .eduorbit file from
backups/ to separate private storage. Never commit archives or credentials.

Replace the example filename with your actual archive path.

```powershell
python school_backup.py verify backups/example.eduorbit
python school_backup.py restore backups/example.eduorbit --sqlite backups/review.sqlite3
```

The SQLite review copy contains readable personal data and password hashes.
Protect it and remove it after review. For PostgreSQL recovery use
`python school_backup.py restore backups/example.eduorbit --supabase`.
Supply a **new empty** destination session pooler URL. The tool refuses
existing tables. If restoration fails, leave production untouched and retry
with another empty destination. Test login, roles, links, attendance and
reports privately before switching Render. Pause writes during a planned
cutover so changes after the snapshot are not lost.

Scope covers Django users, groups, school profiles, courses, students,
teachers, attendance and portal activity across all schools. Sessions, OTPs,
login limits, Django admin history, custom database objects, Supabase Auth,
Storage, uploaded files and deployment secrets are excluded. This is a
logical application backup. Keep separate infrastructure recovery records.
Run `python backup_checks.py` for a disposable SQLite round-trip test.

### Activity logs

Open **Accounts → Activity logs** as a principal or superuser. Search by
username, action or record, or filter by category and local date. The page
shows 25 events at a time for the current school, newest first.

The portal records sign-ins, explicit sign-outs, login pauses, password
changes, account management, student, teacher and course changes, attendance
saves and CSV downloads. Bulk attendance produces one class summary. A login
pause identifies the affected account, not the person who attempted sign-in.
Passwords, codes and recovery email fields are excluded. Usernames and
record identifiers are retained, so restrict access to database backups.

Run migrations before deployment. Logging starts after deployment and
does not reconstruct earlier activity. The log is read-only in the portal.
It has no automatic expiry. Direct database edits, Django admin changes and
session timeouts are outside this portal log.

### Session timeout

All roles stay signed in on the same browser for 24 hours after the last
request. Closing the browser keeps the session if cookies are retained.
After expiry, the next protected request requires a new sign-in, including
email verification for administrators. Sign out before leaving a shared device.

### Password attempt limits

All roles share the same policy. Five incorrect passwords within a 15-minute
window pause sign-in for that username for 15 minutes from the fifth failure.
Further attempts do not extend the pause. The response includes a Retry-After
header. The limit follows the username across browsers and servers. Unknown
names get the same treatment. Expired counters are removed during login.

A correct password before lockout clears the counter. Administrator OTP
verification still applies. During a pause, use Forgot password or ask the
school administrator for a temporary password. Completing either reset clears
the pause. This limit does not restrict attempts spread across different names.

### Administrator sign-in

Before deploying, run `python manage.py migrate --noinput` and confirm that
every active superuser and principal has a unique working email address
and that transactional mail is configured. Existing admin sessions must
sign in again. Use the school login page even when accessing Django admin.

After password verification, enter the six-digit email code in the same
browser within five minutes. Only the latest code works. After five failed
attempts or expiry, sign in again. Resends require a one-minute wait and a
valid pending login. Each administrator can request ten codes per hour.
Students, parents and teachers keep their existing sign-in flow.

Email is also the password recovery channel. Secure the mailbox with
independent MFA. If the mailbox is unavailable, the superuser can correct
a principal's recovery address after verifying identity. The deployment
owner needs trusted server access to repair a superuser's missing email.

### Password recovery

Apply migrations before serving the new recovery pages. Old reset links expire
when the OTP flow replaces them. The recovery address is the login account's
email, which may differ from the student record. Accounts without a unique,
active recovery email need help from the school administrator.

**Forgot username?** emails just the username. **Forgot password?** emails
the username and a six-digit code. Enter the code in the requesting browser
and choose a new password within ten minutes. A replacement code invalidates
the previous one. Each code allows five guesses. Requests are limited to one
per minute per action and five emails per account per hour.

On Render Free, use Brevo HTTPS instead of SMTP. Verify the sender in Brevo
and set these private Render environment variables before deploying.

- `BREVO_API_KEY` holds a Brevo API key.
- `DEFAULT_FROM_EMAIL` holds the verified sender address alone.

Run `python manage.py migrate --noinput` as part of deployment. Test both
actions with a school test account and check the inbox and spam folder.
Provider errors appear as "Recovery delivery failed" in server logs. Delivery
runs in the web process after commit, so interrupted sends require a new request.
Never commit the key or share codes.

For local Gmail SMTP, leave BREVO_API_KEY unset and run
`.venv\Scripts\python manage.py setup_gmail`. The command saves the Gmail
app password in plaintext in the private user profile at
`~/.student-portal/gmail.json`. Keep this file private.

### Access

Public signup is closed. Sign in again after the authentication backend upgrade.
The existing superuser manages **My School** in the portal. Only platform
superusers have access to the global Django admin. Use that admin to rename
the initial school or create a second school, a non-staff user and a principal
profile linked to that school. Usernames are globally unique.

For the default school, sign in as the superuser and open **Accounts → Create
principal account**. Enter the principal's full name, username, unique recovery
email and temporary password. Confirm with your own password. The principal
gets school administration access without Django staff or superuser rights.

New principal, teacher and parent logins require a recovery email. Students may
leave it blank. Existing accounts are unchanged. Use **Accounts** to search by
username or student roll number, including linked parents. Verify identity and
check the role before sharing a username or changing recovery details.

For users without inbox access, choose **Reset password**, confirm your own
password and share the generated temporary password privately. It appears
only on the result page. The user must replace it before accessing their
dashboard. **Change recovery email** updates the login address separately from
the student or teacher record. Only the superuser can manage principal accounts.

1. A principal registers classes, students and teachers.
2. Open **Accounts** to create a school login. Select a student, a parent’s
   children, or a teacher and their assigned classes. Provide the temporary
   password privately. The first sign-in requires a different password.
3. Use **Manage assignments** to change links, or deactivate unused logins.
   Ordinary Django group permissions cannot expand portal roles.
4. Principals and assigned teachers may mark and correct attendance individually
   or in bulk. The roster and its history follow the student's current class.
5. Student and parent accounts have read-only access to linked attendance and
   attendance reports. Percentages use recorded dates only. No marks means
   no percentage. Academic results and online learning remain future work.

### Verification

```powershell
.venv\Scripts\python manage.py check
.venv\Scripts\python manage.py makemigrations --check --dry-run
.venv\Scripts\python manage.py test
```

The optional browser test needs Node.js, Google Chrome and Playwright.
It runs on a temporary test database.

```powershell
npm install --no-save --package-lock=false playwright
.venv\Scripts\python browser_check.py
```
