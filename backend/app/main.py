from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import Base, engine
from sqlalchemy import text

from app.routes import (
    project_routes,
    rider_routes,
    auth_routes,
    customer_routes,
    delivery_area_routes,
    
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        for col in ("picked_up_at", "out_for_delivery_at", "delivered_at"):
            try:
                conn.execute(text(f"ALTER TABLE orders ADD COLUMN {col} DATETIME"))
            except Exception:
                pass
    yield


app = FastAPI(title="Ranna's Kitchen API", version="1.0", lifespan=lifespan)

# CORS setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return '{"message": "Welcome to ProjectMaker API 🚀"}'

# Include project routes
app.include_router(project_routes.router)
app.include_router(rider_routes.router)
app.include_router(auth_routes.router)
app.include_router(customer_routes.router)
app.include_router(delivery_area_routes.router)
