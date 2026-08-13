from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models import Customer, WalletTransaction
from app.constants import (
    WALLET_TXN_CREDIT,
    WALLET_TXN_DEBIT,
    WALLET_TXN_EXPIRY,
    WALLET_TXN_REFUND,
    WALLET_EXPIRY_DAYS,
)

CREDIT_TYPES = (WALLET_TXN_CREDIT, WALLET_TXN_REFUND)


def credit_wallet(
    db: Session,
    customer: Customer,
    amount: float,
    reason: str,
    txn_type: str = WALLET_TXN_CREDIT,
    expiry_days: int = WALLET_EXPIRY_DAYS,
) -> WalletTransaction:
    if amount <= 0:
        raise ValueError("Amount must be positive")

    customer.wallet_balance += amount

    txn = WalletTransaction(
        customer_id=customer.id,
        type=txn_type,
        amount=amount,
        reason=reason,
        remaining_amount=amount,
        expiry_date=datetime.utcnow() + timedelta(days=expiry_days),
    )
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return txn


def expire_credits(db: Session, customer: Customer) -> float:
    now = datetime.utcnow()
    expired = (
        db.query(WalletTransaction)
        .filter(
            WalletTransaction.customer_id == customer.id,
            WalletTransaction.type.in_(CREDIT_TYPES),
            WalletTransaction.remaining_amount > 0,
            WalletTransaction.expiry_date.isnot(None),
            WalletTransaction.expiry_date < now,
        )
        .all()
    )

    total = 0.0
    for txn in expired:
        total += txn.remaining_amount
        txn.remaining_amount = 0.0

    if total > 0:
        customer.wallet_balance -= total
        db.add(
            WalletTransaction(
                customer_id=customer.id,
                type=WALLET_TXN_EXPIRY,
                amount=round(total, 2),
                reason="Expired wallet credit",
                remaining_amount=0.0,
                expiry_date=None,
            )
        )
        db.commit()

    return round(total, 2)


def debit_wallet(
    db: Session,
    customer: Customer,
    amount: float,
    reason: str,
) -> WalletTransaction:
    if amount <= 0:
        raise ValueError("Amount must be positive")

    expire_credits(db, customer)

    if customer.wallet_balance < amount:
        raise ValueError("Insufficient wallet balance")

    # FIFO: consume oldest credits first
    remaining = amount
    credits = (
        db.query(WalletTransaction)
        .filter(
            WalletTransaction.customer_id == customer.id,
            WalletTransaction.type.in_(CREDIT_TYPES),
            WalletTransaction.remaining_amount > 0,
        )
        .order_by(WalletTransaction.created_at.asc())
        .all()
    )

    for credit in credits:
        if remaining <= 0:
            break
        take = min(credit.remaining_amount, remaining)
        credit.remaining_amount -= take
        remaining -= take

    customer.wallet_balance -= amount

    txn = WalletTransaction(
        customer_id=customer.id,
        type=WALLET_TXN_DEBIT,
        amount=amount,
        reason=reason,
        remaining_amount=0.0,
        expiry_date=None,
    )
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return txn


def wallet_balance(db: Session, customer: Customer) -> float:
    expire_credits(db, customer)
    return customer.wallet_balance
