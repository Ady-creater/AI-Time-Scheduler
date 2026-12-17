# Daybook — AI Time Scheduler

Daybook is a full-stack daily-planning app. A React interface lets users sign
up or sign in, submit their routine and priorities, view a health summary,
generate and revise a daily schedule in plain language, and inspect a daily
schedule summary. The FastAPI backend uses LangChain/LangGraph with Google
Gemini (`gemini-2.5-flash`) to generate and revise schedules, PostgreSQL with
SQLAlchemy for persistence, and OAuth2 + JWT tokens for authentication.

## Project structure

```text
backend/
  agent_logic.py       LangGraph nodes and Gemini LLM prompts
  auth.py              Argon2 password hashing, JWT tokens, and Google OAuth2 helpers
  config.py            Pydantic settings loaded from backend/.env
  database.py          SQLAlchemy engine, session dependency, and table initialization
  main.py              FastAPI endpoints (health, auth, profile, schedules, summary)
  models.py            SQLAlchemy ORM models (users, user_profiles, schedule)
  schedule_summary.py  Daily schedule metrics calculation
  schemas.py           Pydantic request/response schemas
frontend/
  src/
    api.js             Authenticated fetch client with JWT refresh handling
    App.jsx            Session restoration, auth/profile/schedule workflow
    health.js          BMI and health status calculation
    components/
      AuthForm.jsx     Sign-in and account registration form
      HealthCard.jsx   BMI and health guidance display
      ModifyBar.jsx    Natural-language schedule revision input
      ProfileForm.jsx  Daily routine and priorities form
      ScheduleTimeline.jsx  Daily timeline view
  package.json         Vite scripts and frontend dependencies
requirements.txt       Python dependencies
```

## Requirements

Before setting up Daybook, make sure you have the following installed or available:
- Python 3.10 or later
- Node.js and npm
- PostgreSQL (running locally or accessible via `DATABASE_URL`)
- A Google Gemini API key (`GOOGLE_API_KEY`)

Install Python dependencies:

```bash
python -m pip install -r requirements.txt
```

## Database setup

Create the PostgreSQL database (owned by your configured database user so
SQLAlchemy can create tables on startup):

```sql
CREATE DATABASE time_manager OWNER adyuser;
```

On startup, `init_db()` in `backend/database.py` automatically creates the
`users`, `user_profiles`, and `schedule` tables if they do not exist.

## Configuration

Create `backend/.env` and set your credentials and secrets:

```dotenv
GOOGLE_API_KEY="your_google_gemini_api_key"
SECRET_KEY="your_jwt_signing_secret"

# Optional (defaults shown)
DATABASE_URL="postgresql://adyuser:134424@localhost/time_manager"
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# Optional Google OAuth2 login
GOOGLE_CLIENT_ID="your_google_oauth_client_id"
GOOGLE_CLIENT_SECRET="your_google_oauth_client_secret"
GOOGLE_REDIRECT_URI="http://localhost:8000/api/auth/google/callback"
FRONTEND_URL="http://localhost:5173"
```

<<<<<<< HEAD
Keep credentials out of source control. `backend/config.py` and
`backend/agent_logic.py` load `backend/.env` automatically regardless of the
working directory.

=======
>>>>>>> e6f5cfc99c4a1143b6a364a6c25fa01a451ecbed
## Run locally

Start the backend in one terminal:

```bash
cd backend
python -m uvicorn main:api --reload --port 8000
```

Start the frontend in another terminal:

```bash
cd frontend
npm install
npm run dev
```
Keep both terminal sessions running while using the application.

The frontend defaults to `http://localhost:8000`. To point it at another backend
URL, set `VITE_API_BASE` in the frontend environment:

```dotenv
VITE_API_BASE=http://localhost:8000
```

## API endpoints

### Health & Authentication

- `GET /api/health` — verifies API and PostgreSQL database connectivity (`SELECT 1`)
- `POST /api/users/register` — registers a new user account
- `POST /api/users/token` — OAuth2 password login (accepts username or email) returning JWT `access_token` and `refresh_token`
- `POST /api/users/refresh` — exchanges a valid `refresh_token` for a new token pair
- `GET /api/users/me` / `PATCH /api/users/me` — read or update the authenticated user
- `GET /api/auth/google/login` / `GET /api/auth/google/callback` — optional Google OAuth2 flow returning app JWT tokens

### Profile & Schedules (requires `Authorization: Bearer <access_token>`)

- `GET /api/profile` / `PUT /api/profile` — read or upsert the user's saved routine profile
- `POST /api/schedule` — saves the profile, generates a daily schedule via LangGraph/Gemini, persists tasks in PostgreSQL, and returns them
- `GET /api/schedules` — returns the authenticated user's persisted schedule tasks
- `POST /api/schedules` — adds a task to the user's saved schedule
- `PATCH /api/schedules/{task_id}` / `DELETE /api/schedules/{task_id}` — updates (e.g., completion status) or deletes a saved task
- `POST /api/modify` — revises the provided or persisted schedule from a plain-language request and saves the updated schedule to PostgreSQL
- `POST /api/summary` — computes task count, total hours, and longest task for the provided or persisted schedule

## Current limitations

- Schedules are persisted per user as a single-day routine intended to be
  repeatable for 21 days rather than as a 21-day multi-date calendar.
- Health status is calculated in the frontend and shown as guidance, not as a
  medical diagnosis.
<<<<<<< HEAD
- The React frontend currently provides username/email + password sign-in and
  registration; Google OAuth2 is available on the backend when configured.
- Older interactive terminal helpers in `backend/agent_logic.py` (such as
  `user_profile_node` and `schedule_tool`) are not used by the HTTP endpoints.
=======
- The agent's prompt and API behavior are evolving; some older interactive
  graph functions still use terminal input and are not used by the HTTP

## Reporting Issues

  If you find a bug or face a problem while using Daybook, please "open an issue" (https://github.com/Ady-creater/AI-Time-Scheduler/issues).

When reporting a problem, include:

- What you were trying to do.
- What happened.
- Any error message you received.
  endpoints.


## Backend & Database
- Database integration and API health checks configured with FastAPI and PostgreSQL (Neon).
- Environment variables (`.env`) kept private and excluded from the repository.
>>>>>>> e6f5cfc99c4a1143b6a364a6c25fa01a451ecbed
