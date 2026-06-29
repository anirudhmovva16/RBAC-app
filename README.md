# Role-Based User Management System (RBAC)

A full-stack web application implementing role-based access control with four
roles — **USER → MANAGER → ADMIN → SUPER_ADMIN** — JWT auth (access + refresh),
bcrypt password hashing, role-aware dashboards, and full user management.

| Layer | Stack |
|---|---|
| **Backend** | Python 3.13 · FastAPI · SQLAlchemy · SQLite · python-jose (JWT) · passlib/bcrypt |
| **Frontend** | React 18 · Vite · React Router · Axios |

```
rbac-app/
├── backend/      FastAPI API + SQLite + seed script
├── frontend/     React + Vite SPA
└── README.md
```

---

## 1. Setup & Run Locally

You need **Python 3.11–3.13** and **Node 18+**. (Python 3.14 has no prebuilt
wheels for some deps yet — use 3.13.)

### Backend

```bash
cd backend
python3.13 -m venv rbac
rbac\scripts\activate 
pip install -r requirements.txt
python seed.py                 # creates rbac.db + demo accounts
uvicorn app.main:app --reload --port 8000
```

- API: <http://localhost:8000>
- Interactive docs (Swagger): <http://localhost:8000/docs>

### Frontend

In a second terminal:

```bash
cd frontend
npm install
copy .env.example .env           # optional; defaults to http://localhost:8000
npm run dev
```

- App: <http://localhost:5173>

Open the app, click any demo account on the login screen to auto-fill, and sign in.

### Configuration (env vars, optional)

| Variable | Default | Notes |
|---|---|---|
| `SECRET_KEY` | `dev-secret-change-me-in-production` | **Set this in production** |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Access token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh token lifetime |
| `DATABASE_URL` | `sqlite:///backend/rbac.db` | Any SQLAlchemy URL |
| `CORS_ORIGINS` | `http://localhost:5173,...` | Comma-separated |
| `VITE_API_BASE` (frontend) | `http://localhost:8000` | Backend base URL |

---

## 2. Login Credentials (for testing)

All seeded accounts are `ACTIVE`. Created by `python seed.py`.

| Role | Email | Password |
|---|---|---|
| **Super Admin** | `superadmin@example.com` | `Super@123` |
| **Admin** | `admin@example.com` | `Admin@123` |
| **Manager** | `manager@example.com` | `Manager@123` |
| **User** | `user@example.com` | `User@123` |
| User (team of Manager) | `user2@example.com` | `User@123` |
| User (no team) | `user3@example.com` | `User@123` |

`user@example.com` and `user2@example.com` are assigned to `manager@example.com`'s
team, so the Manager dashboard and "My Team" page are populated out of the box.

---

## 3. Role Permission Matrix

| Capability | USER | MANAGER | ADMIN | SUPER_ADMIN |
|---|:--:|:--:|:--:|:--:|
| Login / logout | ✅ | ✅ | ✅ | ✅ |
| View / edit own profile, change own password | ✅ | ✅ | ✅ | ✅ |
| View own team members | — | ✅ | ✅ | ✅ |
| Update assigned team members (name/email/status) | — | ✅ | ✅ | ✅ |
| View all Users + Managers | — | — | ✅ | ✅ |
| Create / update Users & Managers | — | — | ✅ | ✅ |
| Soft-delete Users & Managers | — | — | ✅ | ✅ |
| Search / filter / export users | — | team | ✅ | ✅ |
| Create / update / delete **Admins** | — | — | — | ✅ |
| View system logs | — | — | — | ✅ |
| Configure system settings | — | — | — | ✅ |
| View active sessions / platform stats | — | — | — | ✅ |

Enforcement lives in `backend/app/deps.py` (`require_role`, `require_min_level`,
`can_manage_role`) and is applied on **every** protected route. The frontend
mirrors it with `ProtectedRoute` (route guards) but the backend is the source of truth.

---

## 4. API Endpoints

Base URL: `http://localhost:8000`. All routes except `/api/auth/*` and
`/api/health` require an `Authorization: Bearer <access_token>` header.

### Auth — `/api/auth`
| Method | Path | Access | Description |
|---|---|---|---|
| POST | `/api/auth/login` | public | Email + password → access & refresh tokens. Records `LOGIN`, updates `last_login`. |
| POST | `/api/auth/refresh` | public | Exchange a valid refresh token for a new pair (old refresh token is revoked — rotation). |
| POST | `/api/auth/logout` | authenticated | Revokes the supplied refresh token (ends the session). |

### Profile / self-service — `/api/users/me`
| Method | Path | Access | Description |
|---|---|---|---|
| GET | `/api/users/me` | any | Current user's profile. |
| PATCH | `/api/users/me` | any | Edit own name / email. |
| POST | `/api/users/me/password` | any | Change own password (verifies current password). |

### User management — `/api/users`
| Method | Path | Access | Description |
|---|---|---|---|
| GET | `/api/users` | Manager+ | List users. Manager → own team; Admin → Users+Managers; Super Admin → everyone. Supports `search`, `role`, `status`, `created_from`, `created_to`, `include_deleted`, `page`, `page_size`. |
| GET | `/api/users/export/csv` | Manager+ | Export the (filtered) visible user list as CSV. |
| GET | `/api/users/{id}` | scoped | Fetch one user (subject to visibility rules). |
| POST | `/api/users` | Admin+ | Create a user. Admin may create USER/MANAGER; Super Admin any role. |
| PATCH | `/api/users/{id}` | scoped | Update a user. Manager → team members (name/email/status); Admin/Super Admin → per hierarchy (name/email/status/role/manager_id). |
| DELETE | `/api/users/{id}` | Admin+ | **Soft delete** (`is_deleted = true`). Admin → Users/Managers; Super Admin → anyone (not self). |

### Dashboard — `/api/dashboard`
| Method | Path | Access | Description |
|---|---|---|---|
| GET | `/api/dashboard` | any | Returns role-specific dashboard payload (see below). |

### Super Admin — `/api/admin`
| Method | Path | Access | Description |
|---|---|---|---|
| GET | `/api/admin/logs` | Super Admin | Paginated audit/system logs. Optional `action` filter. |
| GET | `/api/admin/settings` | Super Admin | List system settings. |
| PUT | `/api/admin/settings/{key}` | Super Admin | Update a setting value. |

### Misc
| Method | Path | Access | Description |
|---|---|---|---|
| GET | `/api/health` | public | Liveness check. |

**Dashboard payloads by role:**
- **USER** — profile, account status, last login, recent activity.
- **MANAGER** — team list, team size, active/inactive counts, recent team activity.
- **ADMIN** — total users, total managers, active vs inactive counts, total accounts.
- **SUPER_ADMIN** — users/managers/admins/super-admins counts, **active sessions**, active/inactive users, recent system logs.

---

## 5. Database Structure

SQLite (`backend/rbac.db`), four tables (SQLAlchemy models in `backend/app/models.py`):

### `users`
| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `name` | str | |
| `email` | str | unique, indexed |
| `password_hash` | str | bcrypt hash |
| `role` | enum | `USER` / `MANAGER` / `ADMIN` / `SUPER_ADMIN` |
| `status` | enum | `ACTIVE` / `INACTIVE` |
| `is_deleted` | bool | **soft delete** flag (records are never physically removed) |
| `manager_id` | int FK → users.id | the Manager who owns this account (team assignment) |
| `created_at` | datetime | |
| `last_login` | datetime | updated on each login |

### `refresh_sessions`
One row per issued refresh token — powers session tracking and logout.
| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `jti` | str | unique token id (matches the JWT `jti` claim) |
| `user_id` | int FK → users.id | |
| `created_at` / `expires_at` | datetime | |
| `revoked` | bool | set on logout or refresh rotation |

> **Active sessions** = rows where `revoked = false` AND `expires_at > now`.

### `audit_logs`
System log of significant actions (the Super Admin "system logs" feed).
| Column | Type | Notes |
|---|---|---|
| `id` | int PK | |
| `actor_id` / `actor_email` | who performed the action |
| `action` | str | `LOGIN`, `LOGOUT`, `CREATE_USER`, `UPDATE_USER`, `DELETE_USER`, `UPDATE_SELF`, `CHANGE_PASSWORD`, `UPDATE_SETTING` |
| `target_id` / `target_email` | affected account (if any) |
| `details` | str | free-text summary |
| `timestamp` | datetime | indexed |

### `settings`
Key/value system settings configurable by Super Admin (`site_name`,
`allow_self_registration`, `session_timeout_minutes`, `maintenance_mode`).

---

## 6. Security

- **JWT access + refresh tokens** (`python-jose`, HS256). Access tokens are
  short-lived; refresh tokens are stored server-side (`refresh_sessions`) so they
  can be **revoked** on logout and **rotated** on refresh.
- **Passwords hashed with bcrypt** (`passlib`) — plaintext is never stored.
- **Every protected route checks the caller's role** before responding
  (`deps.py` dependencies + `can_manage_role` hierarchy checks). Login errors are
  uniform to avoid leaking which emails exist.
- **Frontend route guards** (`ProtectedRoute`) redirect unauthenticated users to
  `/login` and under-privileged users to `/dashboard`. The Axios client
  auto-refreshes on 401 and logs out if refresh fails.
- **Input validation** via Pydantic schemas (email format, password length ≥ 8,
  field lengths, enum values).

---

## 7. Bonus Features Included

- ✅ **Dark mode toggle** (persisted in `localStorage`, applied before first paint).
- ✅ **Pagination** on user lists and the system-logs feed.
- ✅ **Export to CSV** of the (filtered) visible user list.
- ✅ **Audit logs** — every login/logout/create/update/delete/setting change is
  recorded and surfaced in the Super Admin **Logs** page and dashboard feed.

_(Email verification on signup was intentionally not included.)_

---

## 8. Quick API Smoke Test

With the backend running:

```bash
# login as super admin
curl -s localhost:8000/api/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"superadmin@example.com","password":"Super@123"}'

# use the returned access_token
curl -s localhost:8000/api/dashboard -H "Authorization: Bearer <ACCESS_TOKEN>"
```
