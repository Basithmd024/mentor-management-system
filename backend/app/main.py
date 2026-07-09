from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from slowapi.errors import RateLimitExceeded

from app.config import settings
from app.database import Base, engine
from app.limiter import limiter

# Import routers AFTER limiter import
from app.auth import router as auth_router
from app.admin import router as admin_router
from app.student import router as student_router
from app.mentor import router as mentor_router
from app.chat import router as chat_router
from app.attendance import router as attendance_router
from app.leave import router as leave_router
from app.project import router as project_router
from app.remark import router as remark_router
from app.mark import router as mark_router
from app.parent import router as parent_router


# Create database tables (only for dev; in prod use Alembic)
import os
if os.getenv("ENV", "development") != "testing":
    Base.metadata.create_all(bind=engine)

app = FastAPI(title="Mentor Management API")

# Attach limiter to app state
app.state.limiter = limiter


# Rate limit exception handler
@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=429,
        content={"detail": "Too many login attempts. Please try again later."}
    )


# CORS
origins = [o.strip() for o in str(settings.FRONTEND_ORIGIN).split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Include routers
app.include_router(auth_router, prefix="/auth", tags=["Auth"])
app.include_router(admin_router, prefix="/admin", tags=["Admin"])
app.include_router(student_router, prefix="/student", tags=["Student"])
app.include_router(mentor_router, prefix="/mentor", tags=["Mentor"])
app.include_router(chat_router, prefix="/chat", tags=["Chat"])
app.include_router(attendance_router, prefix="/attendance", tags=["Attendance"])
app.include_router(leave_router, prefix="/leave", tags=["Leave"])
app.include_router(project_router, prefix="/project", tags=["Project"])
app.include_router(remark_router, prefix="/remark", tags=["Remark"])
app.include_router(mark_router, prefix="/mark", tags=["Mark"])
app.include_router(parent_router, prefix="/parent", tags=["Parent"])


@app.get("/health")
def health():
    return {"status": "ok"}

# Mount static frontend
frontend_dir = os.path.join(os.path.dirname(__file__), "../../frontend")
app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
