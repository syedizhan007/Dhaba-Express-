"""Register, log in, and who am I. (Milestone 4)

Docs: https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlmodel import select
from sqlalchemy.exc import IntegrityError

from app.database import SessionDep
from app.errors import UsernameTaken
from app.models import User
from app.schemas import Token, UserCreate, UserPublic
from app.security import CurrentUser, authenticate_with_lockout, create_access_token, hash_password

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=201)
def register(data: UserCreate, session: SessionDep) -> UserPublic:
    if session.exec(select(User).where(User.username == data.username)).first() is not None:
        raise UsernameTaken()
    user = User(username=data.username, password_hash=hash_password(data.password), role="customer")
    session.add(user)
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        raise UsernameTaken() from error
    session.refresh(user)
    return user


@router.post("/token")
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], session: SessionDep) -> Token:
    user = authenticate_with_lockout(session, form.username, form.password)
    if user is None:
        raise HTTPException(status_code=401, detail="Incorrect username or password",
                            headers={"WWW-Authenticate": "Bearer"})
    return Token(access_token=create_access_token(user.username))


@router.get("/me")
def read_me(user: CurrentUser) -> UserPublic:
    return user
