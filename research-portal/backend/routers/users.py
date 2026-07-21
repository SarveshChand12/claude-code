from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from auth import (
    create_access_token,
    get_current_user,
    hash_password,
    require_supervisor,
    verify_password,
)
from database import get_db
from models import Mode, StudentProfile, User, UserRole
from schemas import DemoUserOut, LoginRequest, RegisterRequest, TokenResponse, UserOut

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.get("/demo-users", response_model=list[DemoUserOut])
def list_demo_users(db: Session = Depends(get_db)):
    """Unauthenticated -- powers the demo login picker. Fine for a throwaway
    demo (shared password, no real data); wouldn't ship this on a real app."""
    users = db.query(User).order_by(User.role, User.id).all()
    profiles_by_user = {p.user_id: p for p in db.query(StudentProfile).all()}

    out = []
    for u in users:
        if u.role == UserRole.supervisor:
            blurb = "Supervisor account"
        else:
            profile = profiles_by_user.get(u.id)
            if profile:
                mode_label = "Full-time" if profile.mode == Mode.full_time else "Part-time"
                blurb = f"{profile.program.value} · {mode_label}"
            else:
                blurb = "New account — sets up their own profile on first login"
        out.append(DemoUserOut(email=u.email, full_name=u.full_name, role=u.role, blurb=blurb))

    out.sort(key=lambda u: (u.role != UserRole.supervisor, u.email))
    return out


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    token = create_access_token({"sub": str(user.id), "role": user.role.value})
    return TokenResponse(access_token=token, role=user.role, user=UserOut.model_validate(user))


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, current_user: User = Depends(require_supervisor), db: Session = Depends(get_db)):
    # Registration is supervisor-gated: supervisors create student logins when
    # onboarding a new student (see POST /api/students/). Supervisor accounts
    # themselves are seeded via seed.py.
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")

    user = User(
        email=payload.email,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        role=payload.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user
