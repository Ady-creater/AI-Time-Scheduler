"""FastAPI application with PostgreSQL persistence and OAuth2/JWT authentication."""

import re
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import text
from sqlalchemy.orm import Session

import models
import schemas
from agent_logic import create_schedule_node, revise_schedule_node
<<<<<<< HEAD
from auth import (
    GOOGLE_AUTH_URL,
    GOOGLE_TOKEN_URL,
    GOOGLE_USERINFO_URL,
    authenticate_user,
    create_access_token,
    create_oauth_state_token,
    create_refresh_token,
    get_current_user,
    get_google_oauth_client,
    get_or_create_oauth_user,
    hash_password,
    verify_oauth_state_token,
    verify_refresh_token,
)
from database import get_db, init_db
from schedule_summary import calculate_schedule_summary

=======
from schedule_summary import calculate_schedule_summary
api = FastAPI()
api.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
>>>>>>> e6f5cfc99c4a1143b6a364a6c25fa01a451ecbed

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


api = FastAPI(title="Daybook AI Time Scheduler API", lifespan=lifespan)
api.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _parse_duration(value: object) -> float:
    """Normalize numeric or string task duration (e.g. '1.5 hours') to float hours."""
    if isinstance(value, (int, float)):
        return max(0.0, float(value))
    if isinstance(value, str):
        match = re.search(r"(\d+(?:\.\d+)?)", value)
        if match:
            num = float(match.group(1))
            if "min" in value.lower() and "hour" not in value.lower():
                return round(num / 60.0, 2)
            return num
    return 0.0


def _serialize_schedule_rows(rows: list[models.Schedule]) -> list[dict]:
    return [
        {
            "task": row.task,
            "start_time": row.start_time,
            "end_time": row.end_time,
            "duration": row.duration,
            "task_suggestion": row.task_suggestion,
            "is_completed": row.is_completed,
        }
        for row in rows
    ]


def _upsert_user_profile(
    db: Session,
    user: models.User,
    profile_data: schemas.UserProfileSchema,
) -> models.UserProfile:
    payload = profile_data.model_dump()
    profile = (
        db.query(models.UserProfile)
        .filter(models.UserProfile.user_id == user.id)
        .first()
    )
    if profile is None:
        profile = models.UserProfile(user_id=user.id, **payload)
        db.add(profile)
    else:
        for key, value in payload.items():
            setattr(profile, key, value)
    db.commit()
    db.refresh(profile)
    return profile


def _replace_user_schedule(
    db: Session,
    user_id: int,
    tasks: list[dict],
) -> list[models.Schedule]:
    db.query(models.Schedule).filter(models.Schedule.user_id == user_id).delete()
    created: list[models.Schedule] = []
    for idx, item in enumerate(tasks):
        if not isinstance(item, dict):
            continue
        row = models.Schedule(
            user_id=user_id,
            task=str(item.get("task", "Unnamed Task"))[:255],
            start_time=str(item.get("start_time", ""))[:50],
            end_time=str(item.get("end_time", ""))[:50],
            duration=_parse_duration(item.get("duration", 0.0)),
            task_suggestion=item.get("task_suggestion"),
            is_completed=bool(item.get("is_completed", False)),
            position=idx,
        )
        db.add(row)
        created.append(row)
    db.commit()
    for row in created:
        db.refresh(row)
    return created


def _issue_token_pair(user: models.User) -> schemas.Token:
    access_token = create_access_token(data={"sub": str(user.id)})
    refresh_token = create_refresh_token(data={"sub": str(user.id)})
    return schemas.Token(
        access_token=access_token,
        token_type="bearer",
        refresh_token=refresh_token,
    )


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------


@api.get("/api/health")
def health_check(db: Annotated[Session, Depends(get_db)]):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}


# ---------------------------------------------------------------------------
# Authentication & User endpoints (OAuth2 + JWT)
# ---------------------------------------------------------------------------


@api.post(
    "/api/users/register",
    response_model=schemas.UserPrivate,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    user_in: schemas.UserCreate,
    db: Annotated[Session, Depends(get_db)],
):
    existing_email = (
        db.query(models.User).filter(models.User.email == user_in.email).first()
    )
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email is already registered.",
        )

    existing_username = (
        db.query(models.User).filter(models.User.username == user_in.username).first()
    )
    if existing_username:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username is already taken.",
        )

    user = models.User(
        username=user_in.username,
        email=user_in.email,
        password_hash=hash_password(user_in.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@api.post("/api/users/token", response_model=schemas.Token)
def login_for_access_token(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[Session, Depends(get_db)],
):
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username/email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user account",
        )
    return _issue_token_pair(user)


@api.post("/api/users/refresh", response_model=schemas.Token)
def refresh_access_token(
    body: schemas.TokenRefreshRequest,
    db: Annotated[Session, Depends(get_db)],
):
    user_id_str = verify_refresh_token(body.refresh_token)
    if not user_id_str:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        user_id = int(user_id_str)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token subject",
        ) from exc

    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )
    return _issue_token_pair(user)


@api.get("/api/users/me", response_model=schemas.UserPrivate)
def read_current_user(
    current_user: Annotated[models.User, Depends(get_current_user)],
):
    return current_user


@api.patch("/api/users/me", response_model=schemas.UserPrivate)
def update_current_user(
    updates: schemas.UserUpdate,
    current_user: Annotated[models.User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    if updates.username and updates.username != current_user.username:
        taken = (
            db.query(models.User)
            .filter(models.User.username == updates.username)
            .first()
        )
        if taken:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username is already taken.",
            )
        current_user.username = updates.username

    if updates.email and updates.email != current_user.email:
        taken = (
            db.query(models.User).filter(models.User.email == updates.email).first()
        )
        if taken:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email is already registered.",
            )
        current_user.email = updates.email

    if updates.image_file is not None:
        current_user.image_file = updates.image_file

    db.commit()
    db.refresh(current_user)
    return current_user


# ---------------------------------------------------------------------------
# External OAuth2 Provider (Google) -> JWT
# ---------------------------------------------------------------------------


@api.get("/api/auth/google/login")
async def google_oauth_login(redirect: bool = Query(default=True)):
    client = get_google_oauth_client()
    state = create_oauth_state_token("google")
    authorization_url, _ = client.create_authorization_url(
        GOOGLE_AUTH_URL,
        state=state,
        access_type="offline",
        prompt="select_account",
    )
    if redirect:
        return RedirectResponse(url=authorization_url)
    return {"authorization_url": authorization_url, "state": state}


@api.get("/api/auth/google/callback", response_model=schemas.Token)
async def google_oauth_callback(
    code: str,
    state: str,
    db: Annotated[Session, Depends(get_db)],
):
    if not verify_oauth_state_token(state, "google"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OAuth state.",
        )

    client = get_google_oauth_client()
    async with client:
        await client.fetch_token(GOOGLE_TOKEN_URL, code=code)
        resp = await client.get(GOOGLE_USERINFO_URL)
        resp.raise_for_status()
        userinfo = resp.json()

    sub = userinfo.get("sub")
    email = userinfo.get("email")
    if not sub or not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google account did not return required identity fields.",
        )

    user = get_or_create_oauth_user(
        db=db,
        provider="google",
        sub=str(sub),
        email=email,
        username_hint=userinfo.get("name"),
    )
    return _issue_token_pair(user)


# ---------------------------------------------------------------------------
# Profile & Schedule endpoints (Protected + PostgreSQL persisted)
# ---------------------------------------------------------------------------


@api.get("/api/profile", response_model=schemas.UserProfileResponse)
def get_profile(
    current_user: Annotated[models.User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    profile = (
        db.query(models.UserProfile)
        .filter(models.UserProfile.user_id == current_user.id)
        .first()
    )
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User profile not found.",
        )
    return profile


@api.put("/api/profile", response_model=schemas.UserProfileResponse)
def upsert_profile(
    profile_in: schemas.UserProfileSchema,
    current_user: Annotated[models.User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    return _upsert_user_profile(db, current_user, profile_in)


@api.post("/api/schedule", response_model=list[schemas.ScheduleTaskResponse])
def schedule(
    body: schemas.ScheduleGenerateRequest,
    current_user: Annotated[models.User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    _upsert_user_profile(db, current_user, body.profile)
    state = {
        "profile": body.profile.model_dump(),
        "responses": [],
        "messages": [],
        "schedule": [],
    }
    state = create_schedule_node(state)
    generated = state.get("schedule") or []
    return _replace_user_schedule(db, current_user.id, generated)


@api.get("/api/schedules", response_model=list[schemas.ScheduleTaskResponse])
def list_schedules(
    current_user: Annotated[models.User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    return (
        db.query(models.Schedule)
        .filter(models.Schedule.user_id == current_user.id)
        .order_by(models.Schedule.position, models.Schedule.id)
        .all()
    )


@api.post(
    "/api/schedules",
    response_model=schemas.ScheduleTaskResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_schedule_task(
    task_in: schemas.ScheduleTaskCreate,
    current_user: Annotated[models.User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    row = models.Schedule(user_id=current_user.id, **task_in.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@api.patch("/api/schedules/{task_id}", response_model=schemas.ScheduleTaskResponse)
def update_schedule_task(
    task_id: int,
    updates: schemas.ScheduleTaskUpdate,
    current_user: Annotated[models.User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    row = (
        db.query(models.Schedule)
        .filter(
            models.Schedule.id == task_id,
            models.Schedule.user_id == current_user.id,
        )
        .first()
    )
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule task not found.",
        )

    for key, value in updates.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return row


@api.delete("/api/schedules/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_schedule_task(
    task_id: int,
    current_user: Annotated[models.User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    row = (
        db.query(models.Schedule)
        .filter(
            models.Schedule.id == task_id,
            models.Schedule.user_id == current_user.id,
        )
        .first()
    )
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule task not found.",
        )
    db.delete(row)
    db.commit()


@api.post("/api/modify", response_model=list[schemas.ScheduleTaskResponse])
def modify(
    body: schemas.ScheduleModifyRequest,
    current_user: Annotated[models.User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    current_schedule = body.schedule
    if current_schedule is None:
        rows = (
            db.query(models.Schedule)
            .filter(models.Schedule.user_id == current_user.id)
            .order_by(models.Schedule.position, models.Schedule.id)
            .all()
        )
        if not rows:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No saved schedule found to modify.",
            )
        current_schedule = _serialize_schedule_rows(rows)

    profile_dict = {}
    if current_user.profile:
        profile_dict = schemas.UserProfileSchema.model_validate(
            current_user.profile, from_attributes=True
        ).model_dump()

    state = {
        "schedule": current_schedule,
        "responses": [{"role": "system", "content": body.message}],
        "messages": [{"role": "user", "content": body.message}],
        "profile": profile_dict,
    }
    state = revise_schedule_node(state)
<<<<<<< HEAD
    revised = state.get("schedule") or []
    return _replace_user_schedule(db, current_user.id, revised)


@api.post("/api/summary", response_model=schemas.ScheduleSummaryResponse)
def get_schedule_summary(
    body: schemas.ScheduleSummaryRequest,
    current_user: Annotated[models.User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    schedule_data = body.schedule
    if schedule_data is None:
        rows = (
            db.query(models.Schedule)
            .filter(models.Schedule.user_id == current_user.id)
            .order_by(models.Schedule.position, models.Schedule.id)
            .all()
        )
        schedule_data = _serialize_schedule_rows(rows)

    return calculate_schedule_summary(schedule_data)
=======
    return state["schedule"]
@api.post("/api/summary")
def get_schedule_summary(body: dict):
    schedule = body.get("schedule", [])

    summary = calculate_schedule_summary(schedule)

    return summary
>>>>>>> e6f5cfc99c4a1143b6a364a6c25fa01a451ecbed
