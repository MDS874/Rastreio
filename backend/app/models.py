from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, String, event
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    amazon_order_id: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False, index=True
    )
    custom_tracking_code: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False, index=True
    )
    real_tracking_code: Mapped[str | None] = mapped_column(
        String(100), nullable=True, index=True
    )
    customer_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )


@event.listens_for(Order, "before_update")
def _set_updated_at(mapper, connection, target: Order) -> None:
    target.updated_at = datetime.now(timezone.utc)
