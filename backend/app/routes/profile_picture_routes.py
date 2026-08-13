from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Customer
from app.schemas import CustomerResponse
from app.uploads import save_profile_pic, delete_profile_pic
from app.utils import get_current_customer


router = APIRouter(prefix="/api/customers/me", tags=["customers"])


@router.post("/profile-picture", response_model=CustomerResponse)
def upload_profile_picture(
    profile_pic: UploadFile = File(...),
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db)
):
    # Remove the old picture (if any) before saving a new one
    delete_profile_pic(customer.profile_pic_url)

    customer.profile_pic_url = save_profile_pic(profile_pic)

    db.commit()
    db.refresh(customer)

    return customer


@router.delete("/profile-picture", response_model=CustomerResponse)
def remove_profile_picture(
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db)
):
    delete_profile_pic(customer.profile_pic_url)

    customer.profile_pic_url = None

    db.commit()
    db.refresh(customer)

    return customer