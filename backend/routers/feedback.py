from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from ..database import get_db
from .. import models, schemas, auth

router = APIRouter(prefix="/feedback", tags=["feedback"])


@router.post("/", response_model=schemas.FeedbackResponse)
def create_feedback(feedback: schemas.FeedbackCreate, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    # If order_id provided, ensure it exists and belongs to the user (unless admin)
    if feedback.order_id:
        order = db.query(models.Order).filter(models.Order.id == feedback.order_id).first()
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")
        if order.customer_id != current_user.id and current_user.role != models.UserRole.ADMIN:
            raise HTTPException(status_code=403, detail="Cannot leave feedback for this order")

    new_fb = models.Feedback(
        order_id=feedback.order_id,
        customer_id=current_user.id,
        rating=feedback.rating,
        review=feedback.review
    )
    db.add(new_fb)
    db.commit()
    db.refresh(new_fb)
    return new_fb


@router.get("/my", response_model=list[schemas.FeedbackResponse])
def get_my_feedback(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    return db.query(models.Feedback).filter(models.Feedback.customer_id == current_user.id).order_by(models.Feedback.created_at.desc()).all()


@router.get("/all", response_model=list[schemas.FeedbackResponse])
def get_all_feedback(db: Session = Depends(get_db), current_admin: models.User = Depends(auth.get_current_admin)):
    return db.query(models.Feedback).order_by(models.Feedback.created_at.desc()).all()
