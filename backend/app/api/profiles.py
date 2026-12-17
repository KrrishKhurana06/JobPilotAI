"""User Profile API endpoints"""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.models import UserProfile
from ..schemas.schemas import UserProfileRead, UserCreate

router = APIRouter(prefix="/profiles", tags=["profiles"])


@router.post("/", response_model=UserProfileRead, status_code=status.HTTP_201_CREATED)
async def create_user(user: UserCreate, db: Session = Depends(get_db)):
    """Create a new user profile"""
    # Check if email already exists
    existing = db.query(UserProfile).filter(UserProfile.email == user.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this email already exists"
        )

    db_user = UserProfile(
        full_name=user.full_name,
        email=user.email
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


@router.get("/{user_id}", response_model=UserProfileRead)
async def get_profile(user_id: str, db: Session = Depends(get_db)):
    """Get a user profile by ID"""
    user = db.query(UserProfile).filter(UserProfile.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User profile not found")
    return user


@router.put("/{user_id}", response_model=UserProfileRead)
async def update_profile(
    user_id: str,
    user_update: dict,
    db: Session = Depends(get_db)
):
    """Update a user profile"""
    user = db.query(UserProfile).filter(UserProfile.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User profile not found")

    for field, value in user_update.items():
        if hasattr(user, field) and value is not None:
            setattr(user, field, value)

    db.commit()
    db.refresh(user)
    return user


@router.get("/", response_model=List[UserProfileRead])
async def list_profiles(db: Session = Depends(get_db)):
    """List all user profiles"""
    profiles = db.query(UserProfile).all()
    return profiles
