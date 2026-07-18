import os

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from routers import meetings, milestones, notes, students, users

# Schema is managed by Alembic (see README: `alembic upgrade head`), not
# created here, so the DB stays in sync with migration history.

app = FastAPI(title="Research Supervision Portal API")

CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(users.router)
app.include_router(students.router)
app.include_router(milestones.router)
app.include_router(meetings.router)
app.include_router(notes.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/admin")
def admin_stub():
    # Placeholder route. Swap this for FastAPI-admin or a custom panel once
    # an admin UI is needed; for now every request is rejected.
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Admin panel not implemented")


# Uncomment to enable the daily overdue-milestone / upcoming-meeting scheduler
# (see backend/tasks.py):
#
# from tasks import start_scheduler
#
# @app.on_event("startup")
# def _startup():
#     start_scheduler()
