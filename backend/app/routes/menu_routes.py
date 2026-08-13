from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Category, FoodItem, FoodPackage, DailyProduction, Stock
from app.schemas import (
    CategoryCreate,
    CategoryUpdate,
    CategoryResponse,
    FoodItemCreate,
    FoodItemUpdate,
    FoodItemResponse,
    FoodPackageCreate,
    FoodPackageUpdate,
    FoodPackageResponse,
    FoodPackageMenuResponse,
    FoodItemMenuResponse,
    DailyProductionCreate,
    DailyProductionUpdate,
    DailyProductionResponse,
    StockAllocateRequest,
    StockResponse,
)

router = APIRouter(prefix="/api", tags=["Menu"])


# ── Categories ────────────────────────────────────────────────

@router.get("/categories", response_model=list[CategoryResponse])
def list_categories(
    active_only: bool = False,
    db: Session = Depends(get_db),
):
    query = db.query(Category)
    if active_only:
        query = query.filter(Category.is_active == True)
    return query.all()


@router.post("/categories", response_model=CategoryResponse)
def create_category(
    payload: CategoryCreate,
    db: Session = Depends(get_db),
):
    existing = db.query(Category).filter(Category.name == payload.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Category name already exists")

    category = Category(**payload.model_dump())
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


@router.get("/categories/{category_id}", response_model=CategoryResponse)
def get_category(
    category_id: int,
    db: Session = Depends(get_db),
):
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    return category


@router.patch("/categories/{category_id}", response_model=CategoryResponse)
def update_category(
    category_id: int,
    payload: CategoryUpdate,
    db: Session = Depends(get_db),
):
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    update_data = payload.model_dump(exclude_unset=True)

    if "name" in update_data:
        existing = db.query(Category).filter(
            Category.name == update_data["name"],
            Category.id != category_id,
        ).first()
        if existing:
            raise HTTPException(status_code=400, detail="Category name already exists")

    for key, value in update_data.items():
        setattr(category, key, value)

    db.commit()
    db.refresh(category)
    return category


@router.delete("/categories/{category_id}")
def delete_category(
    category_id: int,
    db: Session = Depends(get_db),
):
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    db.delete(category)
    db.commit()
    return {"message": "Category deleted successfully"}


# ── Food Items ────────────────────────────────────────────────

@router.get("/food-items", response_model=list[FoodItemResponse])
def list_food_items(
    category_id: int | None = None,
    available_only: bool = False,
    db: Session = Depends(get_db),
):
    query = db.query(FoodItem)
    if category_id is not None:
        query = query.filter(FoodItem.category_id == category_id)
    if available_only:
        query = query.filter(FoodItem.is_available == True)
    return query.all()


@router.post("/food-items", response_model=FoodItemResponse)
def create_food_item(
    payload: FoodItemCreate,
    db: Session = Depends(get_db),
):
    category = db.query(Category).filter(Category.id == payload.category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    existing = db.query(FoodItem).filter(FoodItem.name == payload.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Food item name already exists")

    food_item = FoodItem(**payload.model_dump())
    db.add(food_item)
    db.commit()
    db.refresh(food_item)
    return food_item


@router.get("/food-items/{food_item_id}", response_model=FoodItemResponse)
def get_food_item(
    food_item_id: int,
    db: Session = Depends(get_db),
):
    food_item = db.query(FoodItem).filter(FoodItem.id == food_item_id).first()
    if not food_item:
        raise HTTPException(status_code=404, detail="Food item not found")
    return food_item


@router.patch("/food-items/{food_item_id}", response_model=FoodItemResponse)
def update_food_item(
    food_item_id: int,
    payload: FoodItemUpdate,
    db: Session = Depends(get_db),
):
    food_item = db.query(FoodItem).filter(FoodItem.id == food_item_id).first()
    if not food_item:
        raise HTTPException(status_code=404, detail="Food item not found")

    update_data = payload.model_dump(exclude_unset=True)

    if "category_id" in update_data:
        category = db.query(Category).filter(
            Category.id == update_data["category_id"]
        ).first()
        if not category:
            raise HTTPException(status_code=404, detail="Category not found")

    if "name" in update_data:
        existing = db.query(FoodItem).filter(
            FoodItem.name == update_data["name"],
            FoodItem.id != food_item_id,
        ).first()
        if existing:
            raise HTTPException(status_code=400, detail="Food item name already exists")

    for key, value in update_data.items():
        setattr(food_item, key, value)

    db.commit()
    db.refresh(food_item)
    return food_item


@router.delete("/food-items/{food_item_id}")
def delete_food_item(
    food_item_id: int,
    db: Session = Depends(get_db),
):
    food_item = db.query(FoodItem).filter(FoodItem.id == food_item_id).first()
    if not food_item:
        raise HTTPException(status_code=404, detail="Food item not found")

    db.delete(food_item)
    db.commit()
    return {"message": "Food item deleted successfully"}


# ── Food Packages (Menu Variants) ───────────────────────────

def _get_package(db: Session, package_id: int) -> FoodPackage:
    package = db.query(FoodPackage).filter(FoodPackage.id == package_id).first()
    if not package:
        raise HTTPException(status_code=404, detail="Food package not found")
    return package


@router.get("/food-packages", response_model=list[FoodPackageResponse])
def list_food_packages(
    food_item_id: int | None = None,
    available_only: bool = False,
    db: Session = Depends(get_db),
):
    query = db.query(FoodPackage)
    if food_item_id is not None:
        query = query.filter(FoodPackage.food_item_id == food_item_id)
    if available_only:
        query = query.filter(FoodPackage.is_available == True)
    return query.all()


@router.post("/food-packages", response_model=FoodPackageResponse)
def create_food_package(
    payload: FoodPackageCreate,
    db: Session = Depends(get_db),
):
    food_item = db.query(FoodItem).filter(FoodItem.id == payload.food_item_id).first()
    if not food_item:
        raise HTTPException(status_code=404, detail="Food item not found")

    existing = (
        db.query(FoodPackage)
        .filter(
            FoodPackage.food_item_id == payload.food_item_id,
            FoodPackage.quantity_grams == payload.quantity_grams,
        )
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Package of {payload.quantity_grams}g already exists for this item",
        )

    package = FoodPackage(**payload.model_dump())
    db.add(package)
    db.commit()
    db.refresh(package)
    return package


@router.get("/food-packages/{package_id}", response_model=FoodPackageResponse)
def get_food_package(package_id: int, db: Session = Depends(get_db)):
    return _get_package(db, package_id)


@router.patch("/food-packages/{package_id}", response_model=FoodPackageResponse)
def update_food_package(
    package_id: int,
    payload: FoodPackageUpdate,
    db: Session = Depends(get_db),
):
    package = _get_package(db, package_id)

    update_data = payload.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(package, key, value)

    db.commit()
    db.refresh(package)
    return package


@router.delete("/food-packages/{package_id}")
def delete_food_package(package_id: int, db: Session = Depends(get_db)):
    package = _get_package(db, package_id)
    db.delete(package)
    db.commit()
    return {"message": "Food package deleted successfully"}


# ── Daily Production ────────────────────────────────────────

def _get_production(db: Session, production_id: int) -> DailyProduction:
    production = (
        db.query(DailyProduction)
        .filter(DailyProduction.id == production_id)
        .first()
    )
    if not production:
        raise HTTPException(status_code=404, detail="Production record not found")
    return production


@router.get("/daily-productions", response_model=list[DailyProductionResponse])
def list_daily_productions(
    food_item_id: int | None = None,
    production_date: str | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(DailyProduction)
    if food_item_id is not None:
        query = query.filter(DailyProduction.food_item_id == food_item_id)
    if production_date is not None:
        query = query.filter(DailyProduction.production_date == production_date)
    return query.order_by(DailyProduction.production_date.desc()).all()


@router.post("/daily-productions", response_model=DailyProductionResponse, status_code=201)
def create_daily_production(
    payload: DailyProductionCreate,
    db: Session = Depends(get_db),
):
    food_item = db.query(FoodItem).filter(FoodItem.id == payload.food_item_id).first()
    if not food_item:
        raise HTTPException(status_code=404, detail="Food item not found")

    production = DailyProduction(
        food_item_id=payload.food_item_id,
        total_quantity_grams=payload.total_quantity_grams,
        production_date=payload.production_date,
    )
    db.add(production)
    db.commit()
    db.refresh(production)
    return production


@router.get("/daily-productions/{production_id}", response_model=DailyProductionResponse)
def get_daily_production(production_id: int, db: Session = Depends(get_db)):
    return _get_production(db, production_id)


@router.patch("/daily-productions/{production_id}", response_model=DailyProductionResponse)
def update_daily_production(
    production_id: int,
    payload: DailyProductionUpdate,
    db: Session = Depends(get_db),
):
    production = _get_production(db, production_id)

    update_data = payload.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(production, key, value)

    db.commit()
    db.refresh(production)
    return production


@router.delete("/daily-productions/{production_id}")
def delete_daily_production(production_id: int, db: Session = Depends(get_db)):
    production = _get_production(db, production_id)
    db.delete(production)
    db.commit()
    return {"message": "Production record deleted successfully"}


# ── Stock Allocation ────────────────────────────────────────

@router.get("/stocks", response_model=list[StockResponse])
def list_stocks(
    food_package_id: int | None = None,
    production_id: int | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(Stock)
    if food_package_id is not None:
        query = query.filter(Stock.food_package_id == food_package_id)
    if production_id is not None:
        query = query.filter(Stock.production_id == production_id)
    return query.all()


@router.post("/stocks/allocate", response_model=StockResponse, status_code=201)
def allocate_stock(
    payload: StockAllocateRequest,
    db: Session = Depends(get_db),
):
    package = _get_package(db, payload.food_package_id)
    production = _get_production(db, payload.production_id)

    if production.food_item_id != package.food_item_id:
        raise HTTPException(
            status_code=400,
            detail="Package and production belong to different food items",
        )

    if package.quantity_grams <= 0:
        raise HTTPException(status_code=400, detail="Invalid package size")

    stock = Stock(
        production_id=production.id,
        food_package_id=package.id,
        allocated_quantity_grams=payload.allocated_quantity_grams,
        available_packages=payload.allocated_quantity_grams // package.quantity_grams,
    )
    db.add(stock)
    db.commit()
    db.refresh(stock)
    return stock


# ── Customer Menu (with live stock) ─────────────────────────

def _live_stock(db: Session, package_id: int) -> int:
    total = (
        db.query(func.coalesce(func.sum(Stock.available_packages), 0))
        .filter(Stock.food_package_id == package_id)
        .scalar()
    )
    return int(total or 0)


@router.get("/menu", response_model=list[FoodItemMenuResponse])
def customer_menu(
    category_id: int | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(FoodItem).filter(FoodItem.is_available == True)
    if category_id is not None:
        query = query.filter(FoodItem.category_id == category_id)

    items = query.all()
    result = []
    for item in items:
        packages = []
        for package in item.packages:
            if not package.is_available:
                continue
            stock = _live_stock(db, package.id)
            packages.append(
                FoodPackageMenuResponse(
                    id=package.id,
                    food_item_id=package.food_item_id,
                    quantity_grams=package.quantity_grams,
                    price=package.price,
                    is_available=package.is_available,
                    created_at=package.created_at,
                    item_name=f"{item.name} ({package.quantity_grams}g)",
                    stock=stock,
                )
            )
        result.append(
            FoodItemMenuResponse(
                category_id=item.category_id,
                name=item.name,
                description=item.description,
                image_url=item.image_url,
                is_available=item.is_available,
                is_veg=item.is_veg,
                id=item.id,
                created_at=item.created_at,
                packages=packages,
            )
        )
    return result

