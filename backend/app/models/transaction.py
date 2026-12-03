from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (
        Index("ix_transactions_customer_occurred", "customer_id", "occurred_at"),
        Index("ix_transactions_channel_occurred", "channel", "occurred_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    transaction_ref: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False, index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="INR")
    transaction_type: Mapped[str] = mapped_column(String(32), nullable=False)
    channel: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    merchant_name: Mapped[str] = mapped_column(String(120), nullable=False)
    merchant_category: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    city: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    country: Mapped[str] = mapped_column(String(80), nullable=False, default="India")
    latitude: Mapped[Decimal] = mapped_column(Numeric(9, 6), nullable=False)
    longitude: Mapped[Decimal] = mapped_column(Numeric(9, 6), nullable=False)
    device_id: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="SUCCESS", index=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    is_simulated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    demo_session_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    # Synthetic ground-truth columns strictly for offline evaluation & dataset verification.
    # Never passed to risk engine or ML inference.
    is_synthetic_fraud: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    fraud_scenario: Mapped[str | None] = mapped_column(String(80), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    customer = relationship("Customer", back_populates="transactions")
    account = relationship("Account", back_populates="transactions")
    risk_assessment = relationship(
        "RiskAssessment", back_populates="transaction", uselist=False, cascade="all, delete-orphan"
    )
    fraud_alert = relationship(
        "FraudAlert", back_populates="transaction", uselist=False, cascade="all, delete-orphan"
    )
