from fastapi import FastAPI, Depends ,HTTPException

from passlib.context import CryptContext
import os
from jose import jwt, JWTError
from datetime import datetime, timedelta
from app.database import get_db
from app.models import User,Customer,UserRole,Rider
from fastapi.security import OAuth2PasswordBearer,HTTPBearer,HTTPAuthorizationCredentials
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")
security = HTTPBearer()
from sqlalchemy.orm import Session

#-----------------Config--------------------------
SECRET_KEY = os.getenv("SECRET_KEY", "RTSSecretKeyForJWT")
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", 30))  # Default to 30 minutes if not set

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")



#-----------------JWT Token Generation--------------------------

def create_access_token(user_id: int) -> dict:
    expiry = datetime.utcnow() + timedelta(minutes=EXPIRE_MINUTES)
    payload = {
        "sub": str(user_id),
        "exp": expiry
    }
    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": EXPIRE_MINUTES * 60
    }


def verify_access_token(token : str)->int: 
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return int(user_id)
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")



#------------------BCrypt Password Hashing--------------------------


def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_current_user(
        token: str = Depends(oauth2_scheme),
        db=Depends(get_db)):

    user_id = verify_access_token(token)
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user

def get_current_customer(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> Customer:
    token = credentials.credentials
    user_id = verify_access_token(token)
    customer = db.query(Customer).filter(Customer.id == user_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    return customer

def get_current_admin(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    token = credentials.credentials
    user_id = verify_access_token(token)
    user = db.query(User).filter(User.id == user_id).first()
    if not user or user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Admins only")
    return user


def get_current_rider(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> Rider:
    token = credentials.credentials
    rider_id = verify_access_token(token)
    rider = db.query(Rider).filter(Rider.id == rider_id).first()
    if not rider or not rider.is_active:
        raise HTTPException(status_code=403, detail="Rider not found or inactive")
    return rider



#------------------Haversine Formula for Distance Calculation--------------------------

def haversine_km(lat1, lon1, lat2, lon2):
    from math import radians, sin, cos, sqrt, atan2

    R = 6371.0  # Radius of the Earth in kilometers

    lat1_rad = radians(lat1)
    lon1_rad = radians(lon1)
    lat2_rad = radians(lat2)
    lon2_rad = radians(lon2)

    dlon = lon2_rad - lon1_rad
    dlat = lat2_rad - lat1_rad

    a = sin(dlat / 2)**2 + cos(lat1_rad) * cos(lat2_rad) * sin(dlon / 2)**2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))

    distance_km = R * c
    return distance_km
