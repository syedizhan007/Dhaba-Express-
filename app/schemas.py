"""What comes in and what goes out, with Pydantic. (Milestone 2)

Table models (models.py) stay inside the app. These schemas are the public shape
of our API: they check every request and decide every answer.

Docs: https://pydantic.dev/docs/validation/latest/concepts/models/
      https://pydantic.dev/docs/validation/latest/concepts/fields/
      https://pydantic.dev/docs/validation/latest/concepts/validators/
Test: uv run pytest tests/test_2_schemas.py -x
"""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator

# READY: the only statuses an order can have, and the ones where it stops
OrderStatus = Literal["placed", "paying", "paid", "cooking", "delivered", "failed", "cancelled"]
FINAL_STATUSES = ("delivered", "failed", "cancelled")


# ---------- Users ----------

class UserCreate(BaseModel):
    username: Annotated[str, Field(min_length=3, max_length=20, pattern=r"^[a-z0-9_]+$")]
    password: Annotated[str, Field(min_length=8, max_length=64)]

    @field_validator("username", mode="before")
    @classmethod
    def normalize_username(cls, value):
        return value.strip().lower() if isinstance(value, str) else value


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    role: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- Menu ----------

class DishPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    price: int
    spicy: bool


class DishStaff(DishPublic):
    available: bool


class DishCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Annotated[str, Field(min_length=2, max_length=80)]
    price: Annotated[int, Field(ge=1, le=100000)]
    spicy: bool = False
    available: bool = True

    @field_validator("name", mode="before")
    @classmethod
    def trim_name(cls, value):
        return value.strip() if isinstance(value, str) else value


class DishPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Annotated[str | None, Field(min_length=2, max_length=80)] = None
    price: Annotated[int | None, Field(ge=1, le=100000)] = None
    spicy: bool | None = None
    available: bool | None = None

    @field_validator("name", mode="before")
    @classmethod
    def trim_name(cls, value):
        return value.strip() if isinstance(value, str) else value


class MenuFilter(BaseModel):
    model_config = ConfigDict(extra="forbid")
    max_price: Annotated[int | None, Field(ge=1)] = None
    spicy: bool | None = None
    search: Annotated[str | None, Field(max_length=30)] = None


# ---------- Orders ----------

class OrderItemIn(BaseModel):
    dish_id: Annotated[int, Field(ge=1)]
    quantity: Annotated[int, Field(ge=1, le=20)] = 1


class OrderCreate(BaseModel):
    items: Annotated[list[OrderItemIn], Field(min_length=1, max_length=10)]
    address: Annotated[str, Field(min_length=10, max_length=200)]
    note: Annotated[str | None, Field(max_length=200)] = None

    @field_validator("address", mode="before")
    @classmethod
    def trim_address(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("items")
    @classmethod
    def distinct_dishes(cls, items):
        ids = [item.dish_id for item in items]
        if len(ids) != len(set(ids)):
            raise ValueError("Each dish may appear only once")
        return items


class OrderItemPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    dish_id: int
    dish_name: str
    quantity: int
    unit_price: int
    line_total: int


class OrderPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    status: OrderStatus
    total: int
    address: str
    note: str | None
    delivery_minutes: int | None
    created_at: datetime
    items: list[OrderItemPublic]

    @computed_field
    @property
    def item_count(self) -> int:
        return sum(item.quantity for item in self.items)


class StatusEvent(BaseModel):
    order_id: int
    status: OrderStatus
    delivery_minutes: int | None = None


class ChatMessageIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    body: Annotated[str, Field(min_length=1, max_length=500)]

    @field_validator("body", mode="before")
    @classmethod
    def trim_body(cls, value):
        return value.strip() if isinstance(value, str) else value


class ChatMessagePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    order_id: int
    sender_role: str
    body: str
    created_at: datetime


# ---------- Kitchen and reports ----------

class CookStarted(BaseModel):
    waiting: int


class SalesReport(BaseModel):
    orders: int
    by_status: dict[str, int]
    revenue: int
    best_seller: str | None
