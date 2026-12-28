"""GET /reports/sales for staff. (Milestone 7)"""

from collections import Counter

from fastapi import APIRouter
from sqlmodel import select

from app.database import SessionDep
from app.models import Order
from app.schemas import SalesReport
from app.security import StaffUser

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/sales")
def sales_report(staff: StaffUser, session: SessionDep) -> SalesReport:
    orders = session.exec(select(Order)).all()
    delivered = [order for order in orders if order.status == "delivered"]
    sold = Counter()
    for order in delivered:
        for item in order.items:
            sold[item.dish_name] += item.quantity
    best = sorted(sold, key=lambda name: (-sold[name], name))[0] if sold else None
    return SalesReport(orders=len(orders), by_status=dict(sorted(Counter(o.status for o in orders).items())),
                       revenue=sum(order.total for order in delivered), best_seller=best)
