from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.auth import router as auth_router
from app.api.routes.forecast import router as forecast_router
from app.api.routes.inventory import router as inventory_router
from app.api.routes.optimizer import router as optimizer_router
from app.api.routes.recommendations import router as recommendations_router
from app.api.routes.retail import router as retail_router
from app.api.routes.segmentation import router as segmentation_router

app = FastAPI(
    title="RetailAI-Planner API",
    description="Backend API for RetailAI-Planner",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(retail_router)
app.include_router(segmentation_router)
app.include_router(forecast_router)
app.include_router(recommendations_router)
app.include_router(optimizer_router)
app.include_router(inventory_router)


@app.get("/")
def read_root():
    """Root endpoint pointing to API health and documentation."""
    return {
        "service": "RetailAI-Planner Backend",
        "docs": "/docs",
        "health": "/api/health",
    }
