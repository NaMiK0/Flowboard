from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.api.schemas.user import UserRead
from app.models.board import BoardRole


class BoardCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=1024)
    is_public: bool = False


class BoardUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=1024)
    is_public: bool | None = None


class ColumnCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    position: float | None = None


class ColumnRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    position: float
    board_id: int


class BoardMemberAdd(BaseModel):
    user_id: int
    role: BoardRole = BoardRole.EDITOR


class BoardMemberRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    role: BoardRole
    user: UserRead


class BoardRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    is_public: bool
    owner_id: int
    created_at: datetime


class BoardDetail(BoardRead):
    columns: list[ColumnRead] = []
    members: list[BoardMemberRead] = []
