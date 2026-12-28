"""Public read-only MCP tools. Authorization does not rely on REST middleware."""

from sqlalchemy import func
from sqlmodel import Session, select

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from app.database import engine
from app.models import Dish
from app.schemas import DishPublic

READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False)


def list_available_dishes(max_price: int | None = None, spicy: bool | None = None,
                          search: str | None = None) -> list[dict]:
    """List available dishes with optional maximum price, spice and name filters."""
    if max_price is not None and max_price < 1:
        raise ValueError("max_price must be positive")
    if search is not None and len(search) > 30:
        raise ValueError("search must be 30 characters or fewer")
    statement = select(Dish).where(Dish.available == True)
    if max_price is not None:
        statement = statement.where(Dish.price <= max_price)
    if spicy is not None:
        statement = statement.where(Dish.spicy == spicy)
    if search:
        statement = statement.where(func.lower(Dish.name).contains(search.lower()))
    with Session(engine) as session:
        dishes = session.exec(statement.order_by(Dish.name)).all()
        return [DishPublic.model_validate(dish).model_dump() for dish in dishes]


def get_available_dish_price(name: str) -> dict | None:
    """Get a public selling price by exact dish name; sold-out dishes are hidden."""
    if not name or len(name) > 80:
        raise ValueError("name must be 1–80 characters")
    with Session(engine) as session:
        dish = session.exec(select(Dish).where(Dish.available == True,
                                               func.lower(Dish.name) == name.strip().lower())).first()
        return {"name": dish.name, "price": dish.price} if dish else None


def create_mcp() -> MCPServer:
    server = MCPServer("Dhaba Express public menu",
                       instructions="Only public, available menu information is exposed.")
    server.tool(annotations=READ_ONLY)(list_available_dishes)
    server.tool(annotations=READ_ONLY)(get_available_dish_price)
    return server
