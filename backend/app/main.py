from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes import deliveryarea_routes, project_routes, admin_routes , customer_routes,route_routes,road_routes,order_routes,menu_routes,wallets_routes,rider_routes

app = FastAPI(title="Ranna's Kitchen API", version="1.0")

# CORS setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def _banner():
    print('Built with ❤ for the developer community by SwagCode4U')

@app.get("/")
def root():
    return '{"message": "Welcome to Ranaas Kitchen"}'

# Include project routes
app.include_router(project_routes.router)
app.include_router(admin_routes.router)
app.include_router(deliveryarea_routes.router)
app.include_router(customer_routes.router)
app.include_router(route_routes.router)
app.include_router(road_routes.router)
app.include_router(order_routes.router)
app.include_router(menu_routes.router)
app.include_router(wallets_routes.router)
app.include_router(rider_routes.router)


