# Multi-Tenant Project Management Backend

A production-style, multi-tenant SaaS backend for a Project Management platform,
built with **Python 3.12, Flask, Flask-RESTX, MongoDB (PyMongo), Redis, JWT, and Docker**.

## Features

- **Multi-tenancy** — every document is scoped by `organization_id`; cross-tenant access
  is impossible even when guessing/forging another tenant's document ID.
- **Authentication** — Register Organization, Register User, Login, Refresh Token, Logout.
  Access tokens are short-lived JWTs; refresh tokens are JWTs whose validity is tracked in
  Redis (rotated on every refresh, revoked on logout, access tokens blacklisted on logout).
- **RBAC** — four roles: `super_admin`, `admin`, `manager`, `employee`, enforced per-endpoint.
- **Projects & Tasks** — full CRUD, status/priority enums, assignment, deadlines.
- **Comments** — threaded per task, with edit timestamps.
- **Activity Logs** — every mutating action writes an audit entry (user, entity, action,
  old value, new value, timestamp).
- **Notifications** — generated on task assignment, status change, and new comments;
  supports list/mark-read/unread-count.
- **Dashboard** — total/completed/pending/overdue tasks, tasks per user, project progress,
  average completion time — cached in Redis.
- **Search** — keyword + status + priority + date range + pagination + sorting, across
  projects, tasks, and users.
- **File Uploads** — attachments for projects and tasks, stored on a per-organization disk
  path (swap `app/utils/file_storage.py` for an S3/GCS-backed implementation in production).
- **API standards** — consistent `{success, message, data}` envelope, proper HTTP status
  codes, global exception handler, request validation via Marshmallow.
- **Performance** — pagination/filtering/sorting everywhere, MongoDB indexes, Redis response
  caching (dashboard + project listings) with invalidation on writes.
- **Security** — rate limiting (Flask-Limiter + Redis), security headers (Helmet-equivalent),
  CORS, input validation, parameterized Mongo queries (no injection surface), env-based config.
- **Docs** — Swagger UI at `/api/docs`.
- **Tests** — unit tests (services) + integration tests (HTTP endpoints, RBAC, tenant
  isolation) using `mongomock` + `fakeredis`, no live infra required.

## Tech Stack

| Concern        | Choice                          |
|----------------|----------------------------------|
| Language       | Python 3.12                      |
| Framework      | Flask + Flask-RESTX (Swagger)    |
| Database       | MongoDB (PyMongo, no ORM)        |
| Cache/Sessions | Redis                            |
| Auth           | JWT (PyJWT) + bcrypt             |
| Tests          | Pytest + mongomock + fakeredis   |
| Containers     | Docker + docker-compose          |

## Project Structure

```
project/
├── app/
│   ├── config.py            # Env-based configuration
│   ├── extensions.py        # Mongo / Redis / Limiter singletons
│   ├── models/               # Document schemas + factory functions
│   ├── repositories/         # MongoDB data access (tenant-scoped)
│   ├── services/              # Business logic, orchestrates repos
│   ├── routes/                 # Flask-RESTX namespaces/resources
│   ├── middleware/             # Error handling, rate limiting, security headers
│   └── utils/                   # Security, validation, pagination, decorators, storage
├── tests/
│   ├── unit/                    # Service-layer unit tests
│   ├── integration/             # End-to-end HTTP tests (RBAC, tenancy)
│   └── conftest.py               # mongomock/fakeredis-backed app fixture
├── uploads/                        # Local file storage root (mounted volume in Docker)
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── run.py
```

## Running Locally with Docker (recommended)

```bash
cp .env.example .env
docker-compose up --build
```

This starts the backend, MongoDB, and Redis with a single command. The API is then
available at `http://localhost:5000/api/v1`, and Swagger docs at
`http://localhost:5000/api/docs`.

## Running Without Docker

```bash
python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Ensure a local MongoDB and Redis are running and match the .env values
python run.py
```

## Running Tests

```bash
pip install -r requirements.txt
pytest
```

Tests run entirely against `mongomock` and `fakeredis`, so no live MongoDB/Redis instance
is required to execute the suite.

## Example: End-to-End Flow

```bash
# 1. Register an organization (creates a super_admin user)
curl -X POST http://localhost:5000/api/v1/auth/register-organization \
  -H "Content-Type: application/json" \
  -d '{"organization_name":"Acme Corp","organization_slug":"acme","admin_name":"Alice","admin_email":"alice@acme.com","admin_password":"SuperSecret123"}'

# 2. Log in
curl -X POST http://localhost:5000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"alice@acme.com","password":"SuperSecret123","organization_slug":"acme"}'

# 3. Create a project (use the access_token from login)
curl -X POST http://localhost:5000/api/v1/projects \
  -H "Authorization: Bearer <ACCESS_TOKEN>" -H "Content-Type: application/json" \
  -d '{"name":"Website Revamp","status":"Planning","priority":"High"}'
```

## API Response Format

```json
{
  "success": true,
  "message": "Task created successfully",
  "data": {}
}
```

Paginated list endpoints additionally include a `meta` block:

```json
{
  "success": true,
  "message": "Projects fetched successfully",
  "data": [ ... ],
  "meta": {
    "total_count": 42,
    "page": 1,
    "page_size": 20,
    "total_pages": 3,
    "has_next": true,
    "has_prev": false
  }
}
```

## ER Diagram

```mermaid
erDiagram
    ORGANIZATION ||--o{ USER : employs
    ORGANIZATION ||--o{ PROJECT : owns
    ORGANIZATION ||--o{ TASK : owns
    ORGANIZATION ||--o{ NOTIFICATION : scopes
    ORGANIZATION ||--o{ ACTIVITY_LOG : scopes
    ORGANIZATION ||--o{ ATTACHMENT : scopes

    USER ||--o{ PROJECT : creates
    USER ||--o{ TASK : reports
    USER ||--o{ TASK : "is assigned"
    USER ||--o{ COMMENT : writes
    USER ||--o{ NOTIFICATION : receives
    USER ||--o{ ACTIVITY_LOG : performs
    USER ||--o{ ATTACHMENT : uploads

    PROJECT ||--o{ TASK : contains
    PROJECT ||--o{ ATTACHMENT : "has documents"
    TASK ||--o{ COMMENT : "has comments"
    TASK ||--o{ ATTACHMENT : "has attachments"

    ORGANIZATION {
        ObjectId _id PK
        string name
        string slug UK
        bool is_active
        datetime created_at
        bool is_deleted
    }
    USER {
        ObjectId _id PK
        ObjectId organization_id FK
        string name
        string email UK "unique per organization"
        string password_hash
        string role "super_admin|admin|manager|employee"
        bool is_active
        datetime created_at
        bool is_deleted
    }
    PROJECT {
        ObjectId _id PK
        ObjectId organization_id FK
        string name
        string description
        string status "Planning|Active|On Hold|Completed"
        string priority "Low|Medium|High|Critical"
        datetime deadline
        string created_by FK
        array assigned_members FK
        datetime created_at
        bool is_deleted
    }
    TASK {
        ObjectId _id PK
        ObjectId organization_id FK
        string project_id FK
        string title
        string description
        datetime due_date
        string status "Todo|In Progress|Review|Done"
        string assignee FK
        string reporter FK
        string priority
        float estimated_hours
        float actual_hours
        datetime completed_at
        datetime created_at
        bool is_deleted
    }
    COMMENT {
        ObjectId _id PK
        ObjectId organization_id FK
        string task_id FK
        string user FK
        string content
        datetime timestamp
        datetime edited_timestamp
        bool is_deleted
    }
    ACTIVITY_LOG {
        ObjectId _id PK
        ObjectId organization_id FK
        string user FK
        string entity_type
        string entity_id
        string action
        object old_value
        object new_value
        datetime timestamp
    }
    NOTIFICATION {
        ObjectId _id PK
        ObjectId organization_id FK
        string user_id FK
        string type "TASK_ASSIGNED|STATUS_CHANGED|COMMENT_ADDED"
        string message
        bool is_read
        datetime created_at
    }
    ATTACHMENT {
        ObjectId _id PK
        ObjectId organization_id FK
        string entity_type "PROJECT_DOCUMENT|TASK_ATTACHMENT"
        string entity_id FK
        string original_name
        string stored_name
        string path
        int size_bytes
        string uploaded_by FK
        datetime created_at
        bool is_deleted
    }
```

## Architecture Diagram

```mermaid
flowchart TB
    Client["Client (Web / Mobile / Swagger UI)"]

    subgraph Docker["docker-compose"]
        subgraph API["Flask Backend Container"]
            CORS["CORS + Security Headers"]
            RateLimit["Rate Limiter (Flask-Limiter)"]
            Routes["Routes Layer (Flask-RESTX Namespaces)"]
            Middleware["Auth Middleware (JWT decorators, RBAC)"]
            Services["Services Layer (business logic)"]
            Repos["Repositories Layer (PyMongo data access)"]
            ErrorHandler["Global Exception Handler"]
        end
        Mongo[("MongoDB\n(organization_id-scoped collections)")]
        Redis[("Redis\n(refresh tokens, blacklist, cache, rate-limit counters)")]
    end

    Client -->|HTTPS JSON| CORS --> RateLimit --> Routes
    Routes --> Middleware --> Services
    Services --> Repos --> Mongo
    Services --> Redis
    Middleware --> Redis
    RateLimit --> Redis
    Routes -.-> ErrorHandler
    Services -.-> ErrorHandler
```

## Multi-Tenancy Model

Every collection (except `organizations`) stores an `organization_id`. Every repository
method that reads or writes data requires `organization_id` as a parameter and includes it
in the Mongo filter — there is no code path that can fetch a document by `_id` alone. This
guarantees Organization A can never read, update, or delete Organization B's data, even by
guessing or forging IDs. This is covered explicitly in
`tests/integration/test_multi_tenancy.py`.

## Role-Based Access Control

| Action                        | super_admin | admin | manager | employee |
|--------------------------------|:-----------:|:-----:|:-------:|:--------:|
| Register new users             | ✅          | ✅    | ❌      | ❌       |
| Update organization             | ✅          | ❌    | ❌      | ❌       |
| Create / delete projects        | ✅          | ✅    | ✅ (own)| ❌       |
| Update projects                 | ✅          | ✅    | ✅ (own)| ❌       |
| Create tasks                    | ✅          | ✅    | ✅      | ✅       |
| Update/delete tasks             | ✅          | ✅    | ✅      | ✅ (own assigned only) |
| Delete other users              | ✅          | ✅    | ❌      | ❌       |

## Bonus Ideas Not Implemented (Documented for Transparency)

WebSockets, email notifications, background job scheduling, and CSV import/export were
listed as bonus features in the assignment and are intentionally left out of this initial
delivery to keep the core surface area correct and well-tested. The layered architecture
(routes → services → repositories) makes each of these additive: a WebSocket emit call
could be added inside `NotificationService.notify()`, a Celery/RQ worker could consume the
same repositories, and CSV export could be a new method on `SearchService` returning a
streamed response.
