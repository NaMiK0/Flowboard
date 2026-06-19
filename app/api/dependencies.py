from typing import Annotated

import jwt
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import AuthError
from app.core.security import decode_token
from app.database.session import get_session
from app.models.user import User
from app.services.auth_service import AuthService
from app.services.board_service import BoardService
from app.services.card_service import CardService

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_PREFIX}/auth/login")

SessionDep = Annotated[AsyncSession, Depends(get_session)]


async def get_current_user(
    session: SessionDep,
    token: Annotated[str, Depends(oauth2_scheme)],
) -> User:
    try:
        payload = decode_token(token, expected_type="access")
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise AuthError("Could not validate credentials") from exc

    user = await session.get(User, user_id)
    if user is None or not user.is_active:
        raise AuthError("User not found or inactive")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_auth_service(session: SessionDep) -> AuthService:
    return AuthService(session)


def get_board_service(session: SessionDep) -> BoardService:
    return BoardService(session)


def get_card_service(session: SessionDep) -> CardService:
    return CardService(session)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
BoardServiceDep = Annotated[BoardService, Depends(get_board_service)]
CardServiceDep = Annotated[CardService, Depends(get_card_service)]
