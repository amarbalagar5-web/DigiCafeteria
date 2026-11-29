from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from fastapi.encoders import jsonable_encoder
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta
from ..database import get_db
from .. import models, schemas, auth
from ..utils import email_service


router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/register", response_model=schemas.UserResponse)
def register(user: schemas.UserCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(
        (models.User.username == user.username) |
        (models.User.email == user.email) |
        (models.User.mobile_number == user.mobile_number)
    ).first()
    
    if db_user:
        if db_user.username == user.username:
            raise HTTPException(status_code=400, detail="Username already registered")
        if db_user.email == user.email:
            raise HTTPException(status_code=400, detail="Email already registered")
        if db_user.mobile_number == user.mobile_number:
            raise HTTPException(status_code=400, detail="Mobile number already registered")
    
    hashed_password = auth.get_password_hash(user.password)
    # Check if this is the first user, make them admin
    user_count = db.query(models.User).count()
    role = models.UserRole.ADMIN if user_count == 0 else models.UserRole.CUSTOMER
    
    new_user = models.User(
        username=user.username,
        full_name=user.full_name,
        email=user.email,
        mobile_number=user.mobile_number,
        hashed_password=hashed_password,
        role=role
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    # Send welcome email in the background
    if new_user.email:
         background_tasks.add_task(email_service.send_welcome_email, new_user.email, new_user.full_name)

    # Standardize response to a dict to ensure transient attributes are captured
    response_data = jsonable_encoder(new_user)
    return response_data



@router.post("/login", response_model=schemas.Token)
def login_user(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    # Search by username, email, or mobile number
    # We use .all() and loop in case multiple users share an identifier (e.g. mobile)
    # This ensures login works if ANY matching user has the correct password.
    users = db.query(models.User).filter(
        (models.User.username == form_data.username) | 
        (models.User.email == form_data.username) | 
        (models.User.mobile_number == form_data.username)
    ).all()
    
    user = None
    for u in users:
        if auth.verify_password(form_data.password, u.hashed_password):
            user = u
            break

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username, email/mobile or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token_expires = timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth.create_access_token(
        data={
            "sub": user.username, 
            "role": user.role.value,
            "full_name": user.full_name,
            "email": user.email
        }, 
        expires_delta=access_token_expires
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
    }
