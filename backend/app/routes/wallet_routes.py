from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Customer, WalletTransaction
from app.schemas import WalletCreditRequest, WalletResponse
from app.utils import get_current_customer
from app.wallet import credit_wallet, wallet_balance

router = APIRouter(prefix="/api/wallet", tags=["Wallet"])


@router.get("/", response_model=WalletResponse)
def get_wallet(
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db),
):
    balance = wallet_balance(db, customer)

    transactions = (
        db.query(WalletTransaction)
        .filter(WalletTransaction.customer_id == customer.id)
        .order_by(WalletTransaction.created_at.desc())
        .all()
    )

    return {"balance": balance, "transactions": transactions}


@router.post("/credit", response_model=WalletResponse)
def add_credit(
    payload: WalletCreditRequest,
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db),
):
    # NOTE: no admin system yet — this is a dev endpoint.
    # Later it should be admin/owner only, or come from a payment gateway.
    credit_wallet(
        db,
        customer,
        amount=payload.amount,
        reason=payload.reason or "Wallet credit",
    )

    transactions = (
        db.query(WalletTransaction)
        .filter(WalletTransaction.customer_id == customer.id)
        .order_by(WalletTransaction.created_at.desc())
        .all()
    )

    return {"balance": wallet_balance(db, customer), "transactions": transactions}
