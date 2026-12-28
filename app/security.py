"""Passwords, tokens and who is calling. (Milestone 4)

Docs: https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/
"""

import logging
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash
from sqlmodel import Session, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from app.config import get_settings
from app.database import SessionDep, engine, init_db, startup_lock
from app.models import LoginAttempt, User

log = logging.getLogger(__name__)

# READY
password_hash = PasswordHash.recommended()  # Argon2
DUMMY_HASH = password_hash.hash("dummy-password-for-timing")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return password_hash.verify(password, hashed)


def authenticate(session: Session, username: str, password: str) -> User | None:
    """The user, or None. A wrong name and a wrong password must take the same time."""
    user = session.exec(select(User).where(User.username == username.strip().lower())).first()
    if user is None:
        verify_password(password, DUMMY_HASH)
        return None
    return user if verify_password(password, user.password_hash) else None


def lockout_now() -> datetime:
    return datetime.now(UTC)


def authenticate_with_lockout(session: Session, username: str, password: str) -> User | None:
    """Persistent five-failure, one-minute account lock; unknown names verify a dummy hash."""
    normalized = username.strip().lower()
    user = session.exec(select(User).where(User.username == normalized)).first()
    if user is None:
        verify_password(password, DUMMY_HASH)
        return None
    valid_password = verify_password(password, user.password_hash)
    dialect = session.bind.dialect.name
    insert = pg_insert if dialect == "postgresql" else sqlite_insert
    session.execute(insert(LoginAttempt).values(user_id=user.id).on_conflict_do_nothing())
    attempt = session.exec(select(LoginAttempt).where(LoginAttempt.user_id == user.id)
                           .with_for_update()).one()
    current = lockout_now()
    locked_until = attempt.locked_until
    if locked_until is not None and locked_until.tzinfo is None:
        locked_until = locked_until.replace(tzinfo=UTC)
    if locked_until is not None and current < locked_until:
        session.commit()
        return None
    if locked_until is not None:
        attempt.failures = 0
        attempt.locked_until = None
    if valid_password:
        attempt.failures = 0
        attempt.locked_until = None
        session.add(attempt)
        session.commit()
        return user
    attempt.failures += 1
    if attempt.failures >= 5:
        attempt.locked_until = current + timedelta(minutes=1)
    session.add(attempt)
    session.commit()
    return None


def create_access_token(username: str, minutes: int | None = None) -> str:
    """A signed JWT with "sub" (the username) and "exp" (when it expires)."""
    settings = get_settings()
    expire = datetime.now(UTC) + timedelta(minutes=minutes if minutes is not None else settings.token_minutes)
    return jwt.encode({"sub": username, "exp": expire}, settings.secret_key, algorithm=settings.algorithm)


def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], session: SessionDep) -> User:
    """A dependency: the logged-in user, or 401."""
    unauthorized = HTTPException(status_code=401, detail="Could not validate credentials",
                                 headers={"WWW-Authenticate": "Bearer"})
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        username = payload.get("sub")
        if not isinstance(username, str) or not username:
            raise unauthorized
    except InvalidTokenError as error:
        raise unauthorized from error
    user = session.exec(select(User).where(User.username == username)).first()
    if user is None:
        raise unauthorized
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_staff(user: CurrentUser) -> User:
    if user.role != "staff":
        raise HTTPException(status_code=403, detail="Staff only")
    return user


StaffUser = Annotated[User, Depends(require_staff)]


def ensure_staff_account(_: Annotated[None, Depends(init_db, scope="lifespan")]) -> None:
    """Runs once at start, after init_db (see main.py): create the staff account from .env."""
    settings = get_settings()
    with Session(engine) as session:
        startup_lock(session)
        if session.exec(select(User).where(User.username == settings.staff_username)).first() is None:
            session.add(User(username=settings.staff_username,
                             password_hash=hash_password(settings.staff_password), role="staff"))
            session.commit()
            log.info("Created staff account")
