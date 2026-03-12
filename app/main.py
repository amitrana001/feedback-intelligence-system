import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.datasets import router as datasets_router
from app.api.routes.query import router as query_router
from app.api.routes.themes import router as themes_router
from app.api.routes.business_scoping import router as business_scoping_router
from app.core.config import get_settings
from app.db.session import init_db

settings = get_settings()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


app.include_router(datasets_router, tags=["datasets"])
app.include_router(query_router, tags=["query"])
app.include_router(themes_router, tags=["themes"])
app.include_router(business_scoping_router, tags=["business-scoping"])
