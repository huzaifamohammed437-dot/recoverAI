from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.db.models import User
from app.schemas import RegisterIn, LoginIn, TokenOut, UserOut
from app.auth import hash_password, verify_password, create_access_token, get_current_user
from app.services import audit

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=TokenOut)
def register(data: RegisterIn, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "An account with this email already exists")

    user = User(
        email=data.email,
        password_hash=hash_password(data.password),
        company_name=data.company_name,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    audit.record(db, user.id, "user.register", "user", user.id, {"email": user.email})

    token = create_access_token(user)
    return TokenOut(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenOut)
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")

    audit.record(db, user.id, "user.login", "user", user.id)
    token = create_access_token(user)
    return TokenOut(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return UserOut.model_validate(user)


@router.post("/logout-everywhere")
def logout_everywhere(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Bumps token_version, instantly invalidating every previously issued JWT."""
    user.token_version += 1
    db.commit()
    return {"ok": True}
