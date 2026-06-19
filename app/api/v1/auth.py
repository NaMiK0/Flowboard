from typing import Annotated

import jwt
from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.dependencies import AuthServiceDep, CurrentUser, SessionDep
from app.api.schemas.token import RefreshRequest, TokenPair
from app.api.schemas.user import UserCreate, UserRead
from app.core.exceptions import AuthError
from app.core.security import create_access_token, create_refresh_token, decode_token
from app.models.user import User

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def register(data: UserCreate, service: AuthServiceDep) -> User:
    return await service.register(data)


@router.post("/login", response_model=TokenPair)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    service: AuthServiceDep,
) -> TokenPair:
    # OAuth2PasswordRequestForm uses ``username``; we treat it as the email.
    user = await service.authenticate(form_data.username, form_data.password)
    access, refresh = service.issue_tokens(user)
    return TokenPair(access_token=access, refresh_token=refresh)


@router.post("/refresh", response_model=TokenPair)
async def refresh_tokens(data: RefreshRequest, session: SessionDep) -> TokenPair:
    try:
        payload = decode_token(data.refresh_token, expected_type="refresh")
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise AuthError("Invalid refresh token") from exc

    user = await session.get(User, user_id)
    if user is None or not user.is_active:
        raise AuthError("User not found or inactive")

    return TokenPair(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )


@router.get("/me", response_model=UserRead)
async def read_me(current_user: CurrentUser) -> User:
    return current_user
