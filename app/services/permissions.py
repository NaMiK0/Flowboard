"""RBAC helpers shared by the board and card services.

Access model:
  * The board **owner** has full control (implicit ADMIN).
  * A **member** has the role recorded in ``board_members``.
  * On a **public** board any authenticated user gets implicit VIEWER access.
  * Otherwise the user has no access.
"""

from app.core.exceptions import PermissionDeniedError
from app.models.board import Board, BoardMember, BoardRole

# Ordering used for "at least this role" comparisons.
_ROLE_ORDER = {
    BoardRole.VIEWER: 1,
    BoardRole.EDITOR: 2,
    BoardRole.ADMIN: 3,
}


def effective_role(
    board: Board, user_id: int, member: BoardMember | None
) -> BoardRole | None:
    """Return the user's effective role on the board, or ``None`` if no access."""
    if board.owner_id == user_id:
        return BoardRole.ADMIN
    if member is not None:
        return member.role
    if board.is_public:
        return BoardRole.VIEWER
    return None


def require_role(role: BoardRole | None, minimum: BoardRole) -> None:
    """Raise ``PermissionDeniedError`` unless ``role`` meets ``minimum``."""
    if role is None or _ROLE_ORDER[role] < _ROLE_ORDER[minimum]:
        raise PermissionDeniedError(
            f"This action requires at least '{minimum.value}' role on the board"
        )
