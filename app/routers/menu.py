"""GET /menu and GET /menu/{dish_id}. (Milestone 3)

Docs: https://fastapi.tiangolo.com/tutorial/query-param-models/
      https://fastapi.tiangolo.com/tutorial/path-params-numeric-validations/
      https://fastapi.tiangolo.com/tutorial/response-model/
"""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query
from fastapi.responses import Response
from sqlmodel import col, select

from app.database import SessionDep
from app.models import Dish, DishPhoto
from app.schemas import DishPublic, MenuFilter

router = APIRouter(prefix="/menu", tags=["menu"])


@router.get("")
def read_menu(filters: Annotated[MenuFilter, Query()], session: SessionDep) -> list[DishPublic]:
    query = select(Dish).where(Dish.available == True)
    if filters.max_price is not None:
        query = query.where(Dish.price <= filters.max_price)
    if filters.spicy is not None:
        query = query.where(Dish.spicy == filters.spicy)
    if filters.search is not None:
        query = query.where(col(Dish.name).icontains(filters.search))
    return session.exec(query.order_by(Dish.name)).all()


@router.get("/{dish_id}")
def read_dish(dish_id: Annotated[int, Path(ge=1)], session: SessionDep) -> DishPublic:
    dish = session.get(Dish, dish_id)
    if dish is None or not dish.available:
        raise HTTPException(status_code=404, detail="Dish not found")
    return dish


@router.get("/{dish_id}/photo")
def read_photo(dish_id: Annotated[int, Path(ge=1)], session: SessionDep) -> Response:
    dish = session.get(Dish, dish_id)
    if dish is None or not dish.available:
        raise HTTPException(status_code=404, detail="Dish not found")
    photo = session.exec(select(DishPhoto).where(DishPhoto.dish_id == dish_id)).first()
    if photo is None:
        raise HTTPException(status_code=404, detail="Photo not found")
    return Response(content=photo.content, media_type=photo.content_type,
                    headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"})
