# System diagrams (Mermaid)

These editable diagrams can be rendered in VS Code with a Mermaid preview extension,
or copied into a Mermaid-compatible editor. They match the existing models.

## ER diagram
```mermaid
erDiagram
    USERS ||--o| VOLUNTEERS : profile
    USERS ||--o| NGO_PROFILES : organization
    USERS ||--o{ NGO_VOLUNTEER_BLOCKS : restricts
    VOLUNTEERS ||--o{ NGO_VOLUNTEER_BLOCKS : restricted
    VOLUNTEERS ||--o{ VOLUNTEER_SKILLS : has
    SKILLS ||--o{ VOLUNTEER_SKILLS : selected
    VOLUNTEERS ||--o{ VOLUNTEER_INTERESTS : has
    INTERESTS ||--o{ VOLUNTEER_INTERESTS : selected
    VOLUNTEERS ||--o{ AVAILABILITY : has
    EVENT_CATEGORIES ||--o{ EVENTS : classifies
    USERS ||--o{ EVENTS : creates
    EVENTS ||--o{ EVENT_SKILLS : requires
    SKILLS ||--o{ EVENT_SKILLS : matches
    EVENTS ||--o{ EVENT_REGISTRATIONS : receives
    VOLUNTEERS ||--o{ EVENT_REGISTRATIONS : applies
    USERS o|--o{ EVENT_REGISTRATIONS : reviews
    EVENT_REGISTRATIONS ||--o| ATTENDANCE : records
    USERS o|--o{ ATTENDANCE : marks
    ATTENDANCE ||--o| CERTIFICATES : qualifies
    EVENT_REGISTRATIONS ||--o| FEEDBACK : submits
    EVENTS ||--o| ACTIVITIES : reports
    USERS ||--o{ ACTIVITIES : writes
    ACTIVITIES ||--o{ ACTIVITY_IMAGES : contains
    USERS ||--o{ NOTIFICATIONS : receives
    EVENTS o|--o{ NOTIFICATIONS : relates
    USERS o|--o{ AUDIT_LOGS : performs
    NGO_SETTINGS {
      int id PK
      string ngo_name
      string tagline
    }
    USERS {
      int id PK
      string email UK
      string password_hash
      string role
    }
    EVENTS {
      int id PK
      datetime start_datetime
      datetime end_datetime
      datetime registration_deadline
      int capacity
    }
    EVENT_REGISTRATIONS {
      int id PK
      int event_id FK
      int volunteer_id FK
      string status
    }
    ATTENDANCE {
      int id PK
      int registration_id FK
      datetime check_in
      datetime check_out
      string status
    }
```
## DFD level 0
```mermaid
flowchart LR
 V[Volunteer] -->|Profile, application, feedback| S((VolunteerConnect))
 S -->|Event details, status, hours, certificates| V
 A[NGO Admin] -->|Events, decisions, attendance, reports| S
 S -->|Directory, analytics, exports, alerts| A
```
## DFD level 1
```mermaid
flowchart LR
 V[Volunteer] --> P1[1. Authentication and profile]
 A[NGO admin] --> P1
 P1 <--> D1[(Users and profiles)]
 A --> P2[2. Event management]
 P2 <--> D2[(Events and categories)]
 V --> P3[3. Application workflow]
 A --> P3
 P3 <--> D3[(Applications)]
 P3 --> D2
 A --> P4[4. Attendance]
 D3 --> P4
 P4 <--> D4[(Attendance and certificates)]
 A --> P5[5. Activity reporting]
 D2 --> P5
 D4 --> P5
 P5 <--> D5[(Activities and photos)]
 P5 --> A
 P3 --> P6[6. Notifications and feedback]
 P4 --> P6
 V <--> P6
 P6 <--> D6[(Notifications and feedback)]
```
## Use case overview
```mermaid
flowchart LR
 V((Volunteer)) --> Register[Register and manage profile]
 V --> Browse[Browse and apply]
 V --> Hist[View attendance and hours]
 V --> Cert[Download certificates]
 V --> Feed[Submit feedback]
 A((Admin)) --> Manage[Manage events and volunteers]
 A --> Review[Approve or reject applications]
 A --> Att[Record attendance]
 A --> Rep[Publish activities and export reports]
 A --> Settings[Manage NGO settings]
 V --> Login[Login/logout]
 A --> Login
```
## Event lifecycle
```mermaid
stateDiagram-v2
 [*] --> Draft
 Draft --> Upcoming: Publish
 Upcoming --> Ongoing: Start reached
 Ongoing --> Completed: End reached
 Upcoming --> Cancelled: Admin cancel
 Ongoing --> Cancelled: Admin cancel
 Draft --> Deleted: Unused draft only
 Completed --> [*]
 Cancelled --> [*]
```
## System architecture
```mermaid
flowchart TB
 Browser[Browser: HTML CSS JS Bootstrap] <--> Flask[Flask routes and templates]
 Flask <--> Services[Validation, lifecycle, notifications, uploads]
 Services <--> ORM[SQLAlchemy ORM]
 ORM <--> SQLite[(SQLite)]
 Flask --> PDF[ReportLab PDF]
 Flask --> Charts[Chart.js analytics]
```
