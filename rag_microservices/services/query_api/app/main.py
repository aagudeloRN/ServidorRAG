from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from .config import get_settings
from .routers import query, documents, telemetry, ingestion, auth, users, health, graph, projects
from .core.limiter import limiter
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

settings = get_settings()
app = FastAPI(title="Query API", version="1.0.0")

# Rate Limiter setup
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)

# Include routers
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(query.router)
app.include_router(documents.router)
app.include_router(ingestion.router)
app.include_router(health.router)
app.include_router(telemetry.router)
app.include_router(graph.router)
app.include_router(projects.router)

# Mount static files for documents (PDFs)
documents_path = os.getenv("DOCUMENTS_PATH", "/data/documents")
if os.path.exists(documents_path):
    app.mount("/documents", StaticFiles(directory=documents_path), name="documents")

# Mount static files for thumbnails
thumbnails_path = os.getenv("THUMBNAILS_PATH", "/app/data/thumbnails")
if os.path.exists(thumbnails_path):
    app.mount("/thumbnails", StaticFiles(directory=thumbnails_path), name="thumbnails")
