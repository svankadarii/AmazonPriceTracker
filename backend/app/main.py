import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db.database import init_db
from app.api.routes import router
from app.config import BACKEND_PORT

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

app = FastAPI(
    title="Amazon Price Tracker",
    description="Local-only Amazon price tracking API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")


@app.on_event("startup")
def on_startup():
    init_db()
    logging.getLogger(__name__).info(f"Database initialized. Server running on port {BACKEND_PORT}")


@app.get("/")
def root():
    return {"message": "Amazon Price Tracker API", "docs": "/docs"}
