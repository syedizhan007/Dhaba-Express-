"""Staff-only menu management; public menu contracts stay unchanged."""

from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, File, HTTPException, Path, UploadFile
from fastapi.responses import Response
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlmodel import select

from app.database import SessionDep
from app.models import Dish, DishPhoto
from app.photos import MAX_UPLOAD_BYTES, sanitize_image
from app.schemas import DishCreate, DishPatch, DishStaff
from app.security import StaffUser

router = APIRouter(prefix="/staff/menu", tags=["staff menu"])


def name_taken(session: SessionDep, name: str, excluding: int | None = None) -> bool:
    statement = select(Dish).where(func.lower(Dish.name) == name.lower())
    if excluding is not None:
        statement = statement.where(Dish.id != excluding)
    return session.exec(statement).first() is not None


@router.get("", response_model=list[DishStaff])
def list_dishes(staff: StaffUser, session: SessionDep):
    return session.exec(select(Dish).order_by(Dish.name)).all()


@router.post("", status_code=201, response_model=DishStaff)
def create_dish(data: DishCreate, staff: StaffUser, session: SessionDep):
    if name_taken(session, data.name):
        raise HTTPException(status_code=409, detail="Dish name already exists")
    dish = Dish(**data.model_dump())
    session.add(dish)
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        raise HTTPException(status_code=409, detail="Dish name already exists") from error
    session.refresh(dish)
    return dish


@router.patch("/{dish_id}", response_model=DishStaff)
def update_dish(dish_id: Annotated[int, Path(ge=1)], data: DishPatch,
                staff: StaffUser, session: SessionDep):
    changes = data.model_dump(exclude_unset=True)
    if not changes or any(value is None for value in changes.values()):
        raise HTTPException(status_code=422, detail="Provide non-null fields to update")
    dish = session.get(Dish, dish_id)
    if dish is None:
        raise HTTPException(status_code=404, detail="Dish not found")
    if "name" in changes and name_taken(session, changes["name"], dish_id):
        raise HTTPException(status_code=409, detail="Dish name already exists")
    for key, value in changes.items():
        setattr(dish, key, value)
    session.add(dish)
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        raise HTTPException(status_code=409, detail="Dish name already exists") from error
    session.refresh(dish)
    return dish


@router.post("/{dish_id}/photo", status_code=201)
def upload_photo(dish_id: Annotated[int, Path(ge=1)], staff: StaffUser,
                 session: SessionDep, file: UploadFile = File()) -> dict[str, str]:
    if session.get(Dish, dish_id) is None:
        raise HTTPException(status_code=404, detail="Dish not found")
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    content, mime = sanitize_image(data, file.content_type)
    photo = session.exec(select(DishPhoto).where(DishPhoto.dish_id == dish_id)).first()
    if photo is None:
        photo = DishPhoto(id=str(uuid4()), dish_id=dish_id, content_type=mime, content=content)
    else:
        photo.id = str(uuid4())
        photo.content_type = mime
        photo.content = content
    session.add(photo)
    session.commit()
    return {"photo_url": f"/menu/{dish_id}/photo"}


@router.get("/{dish_id}/photo")
def staff_photo(dish_id: Annotated[int, Path(ge=1)], staff: StaffUser,
                session: SessionDep) -> Response:
    photo = session.exec(select(DishPhoto).where(DishPhoto.dish_id == dish_id)).first()
    if photo is None:
        raise HTTPException(status_code=404, detail="Photo not found")
    return Response(content=photo.content, media_type=photo.content_type,
                    headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"})
