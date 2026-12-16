import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from .limite import limiter
from .routes.auth import router as auth_router
from .routes.chat import router as chat_router
from .routes.history import router as history_router
from .routes.ticket import router as health_router

PROJECT_DIR = Path(__file__).resolve().parent.parent
FRONT_DIR = PROJECT_DIR / "front"
ASSETS_DIR = FRONT_DIR / "assets"
DEFAULT_ORIGINS = (
    "https://nexo-ai-agent-front.vercel.app,"
    "http://localhost:3000,"
    "http://127.0.0.1:8000"
)
ALLOWED_ORIGINS = [
    origin.strip().rstrip("/")
    for origin in os.getenv("ALLOWED_ORIGINS", DEFAULT_ORIGINS).split(",")
    if origin.strip()
]
if not ALLOWED_ORIGINS or "*" in ALLOWED_ORIGINS:
    raise RuntimeError(
        "ALLOWED_ORIGINS deve conter origens explícitas; curingas não são permitidos."
    )

app = FastAPI(title="Agente de Suporte IA", version="1.0.0")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.include_router(auth_router)
app.include_router(chat_router)
app.include_router(history_router)
app.include_router(health_router)
app.mount("/assets", StaticFiles(directory=ASSETS_DIR), name="assets")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.middleware("http")
async def adicionar_cabecalhos_seguros(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if request.url.path not in {"/docs", "/redoc"}:
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "base-uri 'self'; "
            "connect-src 'self' https://nexo-suporte-api.onrender.com; "
            "font-src 'self'; "
            "form-action 'self'; "
            "frame-ancestors 'none'; "
            "img-src 'self' data:; "
            "object-src 'none'; "
            "script-src 'self'; "
            "style-src 'self'"
        )
    if (
        request.url.path in {"/api/chat", "/chat"}
        or request.url.path.startswith("/historico/")
        or request.url.path.startswith("/history/")
    ):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/", include_in_schema=False)
def servir_frontend() -> FileResponse:
    return FileResponse(FRONT_DIR / "index.html")
