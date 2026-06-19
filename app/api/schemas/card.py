from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.api.schemas.user import UserRead


class CardCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    column_id: int
    assignee_ids: list[int] = Field(default_factory=list)


class CardUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    assignee_ids: list[int] | None = None


class CardMove(BaseModel):
    column_id: int
    target_position: float | None = None


class CommentCreate(BaseModel):
    content: str = Field(min_length=1)


class CommentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    content: str
    card_id: int
    author_id: int
    created_at: datetime


class CardRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    position: float
    column_id: int
    created_by_id: int | None
    assignees: list[UserRead] = []


class CardDetail(CardRead):
    comments: list[CommentRead] = []
