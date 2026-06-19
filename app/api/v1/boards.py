from fastapi import APIRouter, status

from app.api.dependencies import BoardServiceDep, CurrentUser
from app.api.schemas.board import (
    BoardCreate,
    BoardDetail,
    BoardMemberAdd,
    BoardMemberRead,
    BoardRead,
    BoardUpdate,
    ColumnCreate,
    ColumnRead,
)
from app.models.board import BoardRole

router = APIRouter(prefix="/boards", tags=["boards"])


@router.post("", response_model=BoardDetail, status_code=status.HTTP_201_CREATED)
async def create_board(
    data: BoardCreate, service: BoardServiceDep, user: CurrentUser
) -> BoardDetail:
    board = await service.create_board(data, user)
    return BoardDetail.model_validate(board)


@router.get("", response_model=list[BoardRead])
async def list_boards(service: BoardServiceDep, user: CurrentUser) -> list[BoardRead]:
    boards = await service.list_boards(user)
    return [BoardRead.model_validate(b) for b in boards]


@router.get("/{board_id}", response_model=BoardDetail)
async def get_board(
    board_id: int, service: BoardServiceDep, user: CurrentUser
) -> BoardDetail:
    board = await service.get_board_checked(board_id, user, BoardRole.VIEWER)
    return BoardDetail.model_validate(board)


@router.patch("/{board_id}", response_model=BoardDetail)
async def update_board(
    board_id: int, data: BoardUpdate, service: BoardServiceDep, user: CurrentUser
) -> BoardDetail:
    board = await service.update_board(board_id, data, user)
    return BoardDetail.model_validate(board)


@router.delete("/{board_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_board(
    board_id: int, service: BoardServiceDep, user: CurrentUser
) -> None:
    await service.delete_board(board_id, user)


# ----- members -------------------------------------------------------------


@router.post(
    "/{board_id}/members",
    response_model=BoardMemberRead,
    status_code=status.HTTP_201_CREATED,
)
async def add_member(
    board_id: int,
    data: BoardMemberAdd,
    service: BoardServiceDep,
    user: CurrentUser,
) -> BoardMemberRead:
    member = await service.add_member(board_id, data, user)
    return BoardMemberRead.model_validate(member)


@router.delete(
    "/{board_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def remove_member(
    board_id: int, user_id: int, service: BoardServiceDep, user: CurrentUser
) -> None:
    await service.remove_member(board_id, user_id, user)


# ----- columns -------------------------------------------------------------


@router.post(
    "/{board_id}/columns",
    response_model=ColumnRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_column(
    board_id: int,
    data: ColumnCreate,
    service: BoardServiceDep,
    user: CurrentUser,
) -> ColumnRead:
    column = await service.create_column(board_id, data, user)
    return ColumnRead.model_validate(column)
