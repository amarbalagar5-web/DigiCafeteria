from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session
from typing import List
from ..database import get_db
from .. import models, schemas, auth
from ..utils import email_service
import os
import uuid
import razorpay
import hashlib
import hmac

router = APIRouter(prefix="/orders", tags=["orders"])

@router.post("/", response_model=schemas.OrderResponse)
def place_order(order_data: schemas.OrderCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    total_amount = 0
    order_items = []
    
    for item in order_data.items:
        menu_item = db.query(models.MenuItem).filter(models.MenuItem.id == item.menu_item_id).first()
        if not menu_item or not menu_item.is_available:
            raise HTTPException(status_code=400, detail=f"Item {item.menu_item_id} not available")
        
        item_total = menu_item.price * item.quantity
        total_amount += item_total
        
        order_items.append(models.OrderItem(
            menu_item_id=item.menu_item_id,
            quantity=item.quantity,
            price_at_order=menu_item.price
        ))
    
    new_order = models.Order(
        customer_id=current_user.id,
        customer_name_snapshot=current_user.full_name, # Snapshot the name
        total_amount=total_amount,
        status=models.OrderStatus.PENDING,
        payment_method=order_data.payment_method,
        pickup_time=order_data.pickup_time,
        razorpay_order_id=order_data.razorpay_order_id,
        razorpay_payment_id=order_data.razorpay_payment_id,
        razorpay_signature=order_data.razorpay_signature,
        items=order_items
    )
    
    db.add(new_order)
    db.commit()
    db.refresh(new_order)
    
    # Send order confirmation email
    if current_user.email:
        # Construct order_data for the receipt generator
        order_dict = {
            "id": new_order.id,
            "customer_name": current_user.full_name,
            "created_at": new_order.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            "payment_method": new_order.payment_method,
            "total_amount": new_order.total_amount,
            "pickup_time": new_order.pickup_time,
            "items": [
                {
                    "menu_item_name": item.menu_item_name,
                    "quantity": item.quantity,
                    "price_at_order": item.price_at_order
                }
                for item in new_order.items
            ]
        }
        
        background_tasks.add_task(
            email_service.send_order_confirmation, 
            current_user.email, 
            order_dict
        )

    # Standardize response to a dict to ensure transient attributes are captured
    response_data = jsonable_encoder(new_order)
    # Explicitly add items and customer fields to ensure Pydantic sees them
    # Include menu_item_name manually as jsonable_encoder misses @property fields
    response_data["items"] = [
        {
            **jsonable_encoder(item),
            "menu_item_name": item.menu_item_name,
            "image_url": item.image_url
        }
        for item in new_order.items
    ]
    response_data["customer_username"] = current_user.username
    response_data["customer_name"] = current_user.full_name
    return response_data

@router.get("/my", response_model=List[schemas.OrderResponse])
def get_my_orders(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    return db.query(models.Order).filter(models.Order.customer_id == current_user.id).order_by(models.Order.created_at.desc()).all()

@router.get("/all", response_model=List[schemas.OrderResponse])
def get_all_orders(db: Session = Depends(get_db), current_admin: models.User = Depends(auth.get_current_admin)):
    from datetime import datetime, timedelta
    # Only show orders from the last 24 hours in the "Live" view
    one_day_ago = datetime.utcnow() - timedelta(days=1)
    return db.query(models.Order).filter(models.Order.created_at >= one_day_ago).order_by(models.Order.created_at.desc()).all()

@router.get("/{order_id}", response_model=schemas.OrderResponse)
def get_order_details(order_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    db_order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not db_order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # Check if user is owner or admin
    if db_order.customer_id != current_user.id and current_user.role != models.UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Not authorized to view this order")
    
    # Prepare response data with manual property injection for jsonable_encoder safety
    response_data = jsonable_encoder(db_order)
    response_data["items"] = [
        {
            **jsonable_encoder(item),
            "menu_item_name": item.menu_item_name,
            "image_url": item.image_url
        }
        for item in db_order.items
    ]
    response_data["customer_username"] = db_order.customer.username
    response_data["customer_name"] = db_order.customer_name
    return response_data

@router.patch("/{order_id}/status", response_model=schemas.OrderResponse)
def update_order_status(order_id: int, status: models.OrderStatus, db: Session = Depends(get_db), current_admin: models.User = Depends(auth.get_current_admin)):
    db_order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not db_order:
        raise HTTPException(status_code=404, detail="Order found")
    
    db_order.status = status
    db.commit()
    db.refresh(db_order)
    return db_order

@router.post("/{order_id}/cancel", response_model=schemas.OrderResponse)
def cancel_order(order_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    db_order = db.query(models.Order).filter(models.Order.id == order_id, models.Order.customer_id == current_user.id).first()
    if not db_order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if db_order.status != models.OrderStatus.PENDING:
        raise HTTPException(status_code=400, detail="Only pending orders can be cancelled")
    
    db_order.status = models.OrderStatus.CANCELLED
    
    # Automatically process 50% refund
    db_order.refund_amount = db_order.total_amount * 0.5
    db_order.refund_type = models.RefundType.ORDER_CANCELLATION
    
    db.commit()
    db.refresh(db_order)
    
    # Send cancellation email with order details
    if current_user.email:
        cancel_order_dict = {
            "id": db_order.id,
            "customer_name": current_user.full_name,
            "created_at": db_order.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            "payment_method": db_order.payment_method,
            "total_amount": db_order.total_amount,
            "pickup_time": db_order.pickup_time,
            "refund_amount": db_order.refund_amount,
            "items": [
                {
                    "menu_item_name": item.menu_item_name,
                    "quantity": item.quantity,
                    "price_at_order": item.price_at_order
                }
                for item in db_order.items
            ]
        }
        background_tasks.add_task(
            email_service.send_order_cancellation, 
            current_user.email, 
            db_order.id,
            cancel_order_dict
        )

    # Return as dict for serialization safety
    response_data = jsonable_encoder(db_order)
    response_data["items"] = [
        {
            **jsonable_encoder(item),
            "menu_item_name": item.menu_item_name,
            "image_url": item.image_url
        }
        for item in db_order.items
    ]
    response_data["customer_username"] = current_user.username
    response_data["customer_name"] = current_user.full_name
    return response_data

@router.post("/{order_id}/refund", response_model=schemas.OrderResponse)
def process_refund(order_id: int, refund_type: models.RefundType = models.RefundType.ORDER_CANCELLATION, db: Session = Depends(get_db), current_admin: models.User = Depends(auth.get_current_admin)):
    db_order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not db_order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if db_order.status != models.OrderStatus.CANCELLED:
        raise HTTPException(status_code=400, detail="Only cancelled orders can be refunded")
    
    if db_order.refund_amount > 0:
        raise HTTPException(status_code=400, detail="Refund has already been processed")
    
    # Set refund amount (50% for both types)
    db_order.refund_amount = db_order.total_amount * 0.5
    
    db_order.refund_type = refund_type
    db.commit()
    db.refresh(db_order)

    response_data = jsonable_encoder(db_order)
    response_data["items"] = [
        {
            **jsonable_encoder(item),
            "menu_item_name": item.menu_item_name,
            "image_url": item.image_url
        }
        for item in db_order.items
    ]
    # Add customer info directly matching other routes
    response_data["customer_username"] = db_order.customer.username if db_order.customer else "Unknown"
    response_data["customer_name"] = db_order.customer_name
    return response_data

@router.post("/{order_id}/overtime-cancel", response_model=schemas.OrderResponse)
def overtime_cancel_order(order_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    # Find order
    query = db.query(models.Order).filter(models.Order.id == order_id)
    
    # If not admin, restrict to owner's orders
    if current_user.role != models.UserRole.ADMIN:
        query = query.filter(models.Order.customer_id == current_user.id)
    
    db_order = query.first()
    if not db_order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if db_order.status not in [models.OrderStatus.PENDING, models.OrderStatus.PREPARING]:
        raise HTTPException(status_code=400, detail="Order cannot be cancelled at this stage")
    
    db_order.status = models.OrderStatus.CANCELLED
    db_order.refund_amount = db_order.total_amount * 0.5
    db_order.refund_type = models.RefundType.OVERTIME_CANCELLATION
    
    db.commit()
    db.refresh(db_order)

    # Send overtime cancellation email
    # Determine the recipient email (either the user's or the customer's if admin is calling)
    recipient_email = db_order.customer.email if db_order.customer else None
    
    if recipient_email:
        overtime_order_dict = {
            "id": db_order.id,
            "customer_name": db_order.customer_name,
            "created_at": db_order.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            "payment_method": db_order.payment_method,
            "total_amount": db_order.total_amount,
            "pickup_time": db_order.pickup_time,
            "refund_amount": db_order.refund_amount,
            "items": [
                {
                    "menu_item_name": item.menu_item_name,
                    "quantity": item.quantity,
                    "price_at_order": item.price_at_order
                }
                for item in db_order.items
            ]
        }
        background_tasks.add_task(
            email_service.send_overtime_cancellation,
            recipient_email,
            db_order.id,
            overtime_order_dict
        )

    response_data = jsonable_encoder(db_order)
    response_data["items"] = [
        {
            **jsonable_encoder(item),
            "menu_item_name": item.menu_item_name,
            "image_url": item.image_url
        }
        for item in db_order.items
    ]
    response_data["customer_username"] = db_order.customer.username if db_order.customer else "Unknown"
    response_data["customer_name"] = db_order.customer_name
    return response_data

@router.post("/{order_id}/delay")
def delay_order(
    order_id: int, 
    minutes: int, 
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    db_order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not db_order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if db_order.status not in [models.OrderStatus.PENDING, models.OrderStatus.PREPARING]:
        raise HTTPException(status_code=400, detail="Cannot delay an order that is not pending or preparing")

    # If not admin, must be the owner
    if current_user.role != models.UserRole.ADMIN and db_order.customer_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to delay this order")

    # Extract current minutes
    import re
    current_minutes = 0
    if db_order.pickup_time:
        match = re.search(r'(\d+)', db_order.pickup_time)
        if match:
             current_minutes = int(match.group(1))
    
    new_minutes = current_minutes + minutes
    db_order.pickup_time = f"{new_minutes} Mins"
    db.commit()
    db.refresh(db_order)
    
    return {"message": "Order delayed", "new_pickup_time": db_order.pickup_time}

# Razorpay Client Initialization
RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID", "rzp_test_your_id")
RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET", "your_secret")
razor_client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))

@router.post("/razorpay/create-order")
async def create_razorpay_order(amount: float, current_user: models.User = Depends(auth.get_current_user)):
    try:
        print(f"DEBUG: Creating Razorpay order for amount: {amount}")
        data = {
            "amount": int(amount * 100), # Amount in paise
            "currency": "INR",
            "receipt": f"receipt_{uuid.uuid4().hex[:10]}",
        }
        order = razor_client.order.create(data=data)
        print(f"DEBUG: Razorpay Order created: {order['id']}")
        return {**order, "key_id": RAZORPAY_KEY_ID}
    except Exception as e:
        print(f"DEBUG: Razorpay Error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/razorpay/verify-payment")
async def verify_payment(
    payment_data: dict, 
    db: Session = Depends(get_db), 
    current_user: models.User = Depends(auth.get_current_user)
):
    try:
        # Verify signature
        razor_client.utility.verify_payment_signature({
            'razorpay_order_id': payment_data['razorpay_order_id'],
            'razorpay_payment_id': payment_data['razorpay_payment_id'],
            'razorpay_signature': payment_data['razorpay_signature']
        })
        return {"status": "success"}
    except Exception:
        raise HTTPException(status_code=400, detail="Payment verification failed")
