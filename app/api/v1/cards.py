from fastapi import APIRouter, BackgroundTasks, status

from app.api.dependencies import CardServiceDep, CurrentUser
from app.api.schemas.card import (
    CardCreate,
    CardDetail,
    CardMove,
    CardRead,
    CardUpdate,
    CommentCreate,
    CommentRead,
)

router = APIRouter(prefix="/cards", tags=["cards"])


@router.post("", response_model=CardDetail, status_code=status.HTTP_201_CREATED)
async def create_card(
    data: CardCreate,
    background_tasks: BackgroundTasks,
    service: CardServiceDep,
    user: CurrentUser,
) -> CardDetail:
    card = await service.create_card(data, user, background_tasks)
    return CardDetail.model_validate(card)


@router.get("/{card_id}", response_model=CardDetail)
async def get_card(
    card_id: int, service: CardServiceDep, user: CurrentUser
) -> CardDetail:
    card = await service.get_card(card_id, user)
    return CardDetail.model_validate(card)


@router.patch("/{card_id}", response_model=CardDetail)
async def update_card(
    card_id: int,
    data: CardUpdate,
    background_tasks: BackgroundTasks,
    service: CardServiceDep,
    user: CurrentUser,
) -> CardDetail:
    card = await service.update_card(card_id, data, user, background_tasks)
    return CardDetail.model_validate(card)


@router.post("/{card_id}/move", response_model=CardRead)
async def move_card(
    card_id: int, data: CardMove, service: CardServiceDep, user: CurrentUser
) -> CardRead:
    """Drag-and-drop: move a card to ``column_id`` at ``target_position``."""
    card = await service.move_card(card_id, data, user)
    return CardRead.model_validate(card)


@router.delete("/{card_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_card(
    card_id: int, service: CardServiceDep, user: CurrentUser
) -> None:
    await service.delete_card(card_id, user)


@router.post(
    "/{card_id}/comments",
    response_model=CommentRead,
    status_code=status.HTTP_201_CREATED,
)
async def add_comment(
    card_id: int,
    data: CommentCreate,
    service: CardServiceDep,
    user: CurrentUser,
) -> CommentRead:
    comment = await service.add_comment(card_id, data, user)
    return CommentRead.model_validate(comment)
