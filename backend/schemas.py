"""Pydantic schemas for request/response validation."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserBase(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    email: EmailStr = Field(max_length=120)


class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=128)


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    image_file: str | None = None
    image_path: str


class UserPrivate(UserPublic):
    email: EmailStr
    oauth_provider: str | None = None
    is_active: bool
    created_at: datetime


class UserUpdate(BaseModel):
    username: str | None = Field(default=None, min_length=1, max_length=50)
    email: EmailStr | None = Field(default=None, max_length=120)
    image_file: str | None = Field(default=None, min_length=1, max_length=200)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    refresh_token: str | None = None


class TokenRefreshRequest(BaseModel):
    refresh_token: str


class UserProfileSchema(BaseModel):
    wakeup_time: str | None = None
    sleep_time: str | None = None
    profession: str | None = None
    class_time: str | None = None
    work_time: str | None = None
    height: float | None = Field(default=None, gt=0)
    weight: float | None = Field(default=None, gt=0)
    age: int | None = Field(default=None, gt=0)
    priorities: list[str] | None = None


class UserProfileResponse(UserProfileSchema):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    updated_at: datetime


class ScheduleTaskBase(BaseModel):
    task: str = Field(min_length=1, max_length=255)
    start_time: str = Field(min_length=1, max_length=50)
    end_time: str = Field(min_length=1, max_length=50)
    duration: float = Field(default=0.0, ge=0)
    task_suggestion: Optional[str] = None
    is_completed: bool = False


class ScheduleTaskCreate(ScheduleTaskBase):
    position: int = 0


class ScheduleTaskUpdate(BaseModel):
    task: str | None = Field(default=None, min_length=1, max_length=255)
    start_time: str | None = Field(default=None, min_length=1, max_length=50)
    end_time: str | None = Field(default=None, min_length=1, max_length=50)
    duration: float | None = Field(default=None, ge=0)
    task_suggestion: str | None = None
    is_completed: bool | None = None
    position: int | None = Field(default=None, ge=0)


class ScheduleTaskResponse(ScheduleTaskBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    position: int
    created_at: datetime
    updated_at: datetime


class ScheduleGenerateRequest(BaseModel):
    profile: UserProfileSchema
    health: dict | None = None


class ScheduleModifyRequest(BaseModel):
    message: str = Field(min_length=1)
    schedule: list[dict] | None = None


class ScheduleSummaryRequest(BaseModel):
    schedule: list[dict] | None = None


class ScheduleSummaryResponse(BaseModel):
    total_tasks: int
    total_hours: float
    longest_task: str
    longest_duration: float
