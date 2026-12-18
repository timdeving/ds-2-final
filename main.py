"""Web server entry point.

    .venv/bin/uvicorn main:app --reload      then open http://127.0.0.1:8000

The API lives under /api (interactive docs at /docs); everything else serves the frontend.
With Docker (`docker compose up --build`) an nginx container serves the frontend instead.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from src.api import router
from src.core import settings
from src.managers import NavigatorManager

__all__ = ("app",)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load the map once when the server starts (under a second), not on the first request.
    NavigatorManager.get_current_manager()
    yield


app = FastAPI(title="Tashkent Mini GPS", lifespan=lifespan)

app.include_router(router, prefix="/api")

# Without Docker this app also serves the web page. The backend Docker image has no
# frontend folder, because there the page has its own nginx container.
if settings.FRONTEND_DIR.is_dir():
    app.mount(
        "/", StaticFiles(directory=settings.FRONTEND_DIR, html=True), name="frontend"
    )
