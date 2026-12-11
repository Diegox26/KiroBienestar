"""
main.py — FastAPI application entry point for KiroBienestar.

Startup sequence (via lifespan):
    1. init_db()   – create all tables/indexes (idempotent)
    2. Seed check  – if dimensiones is empty, run run_seed() to populate
                     reference and sample data.

Routers registered under /api/v1:
    catalogos, actividades, cobertura, analytics, reportes (optional)
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.database import init_db

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Lifespan
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    init_db()

    import sqlite3 as _sqlite3
    from backend.database import DB_PATH
    db = _sqlite3.connect(DB_PATH)
    db.execute("PRAGMA foreign_keys = ON")
    try:
        count = db.execute("SELECT COUNT(*) FROM dimensiones").fetchone()[0]
        if count == 0:
            from backend.seed import run_seed
            run_seed(db)
    finally:
        db.close()

    yield
    # Shutdown — nothing to clean up


# ---------------------------------------------------------------------------
# Application
# ---------------------------------------------------------------------------

app = FastAPI(
    title="KiroBienestar API",
    description=(
        "Sistema Automatizado de Consolidación e Informes Trimestrales "
        "de Bienestar al Aprendiz"
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# CORS
# ---------------------------------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------

from backend.routers.catalogos import router as catalogos_router
from backend.routers.actividades import router as actividades_router
from backend.routers.cobertura import router as cobertura_router
from backend.routers.analytics import router as analytics_router
from backend.routers.reportes import router as reportes_router

app.include_router(catalogos_router,   prefix="/api/v1")
app.include_router(actividades_router, prefix="/api/v1")
app.include_router(cobertura_router,   prefix="/api/v1")
app.include_router(analytics_router,   prefix="/api/v1")
app.include_router(reportes_router,    prefix="/api/v1")
