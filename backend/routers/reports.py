from fastapi import APIRouter, Depends, HTTPException
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta
from ..database import get_db
from .. import models, auth

router = APIRouter(prefix="/reports", tags=["reports"])

@router.get("/daily")
def get_daily_report(db: Session = Depends(get_db), current_admin: models.User = Depends(auth.get_current_admin)):
    local_now = datetime.now()
    utc_now = datetime.utcnow()
    offset = local_now - utc_now
    
    today_local = local_now.date()
    start_of_day_local = datetime.combine(today_local, datetime.min.time())
    start_of_day_utc = start_of_day_local - offset
    
    orders = db.query(models.Order).filter(
        models.Order.created_at >= start_of_day_utc,
        models.Order.status != models.OrderStatus.CANCELLED
    ).all()
    
    total_sales = sum(order.total_amount for order in orders)
    total_orders = len(orders)
    
    # Calculate profit
    total_cost = 0
    for order in orders:
        for item in order.items:
            menu_item = db.query(models.MenuItem).filter(models.MenuItem.id == item.menu_item_id).first()
            if menu_item:
                total_cost += (menu_item.cost_price * item.quantity)
    
    profit = total_sales - total_cost
    
    return {
        "date": str(today_local),
        "total_sales": total_sales,
        "total_orders": total_orders,
        "profit": profit
    }

@router.get("/stats")
def get_dashboard_stats(db: Session = Depends(get_db), current_admin: models.User = Depends(auth.get_current_admin)):
    total_orders = db.query(models.Order).count()
    total_revenue = db.query(func.sum(models.Order.total_amount)).filter(models.Order.status != models.OrderStatus.CANCELLED).scalar() or 0
    active_orders = db.query(models.Order).filter(
        models.Order.status.in_([models.OrderStatus.PENDING, models.OrderStatus.PREPARING])
    ).count()
    
    return {
        "total_orders": total_orders,
        "total_revenue": total_revenue,
        "active_orders": active_orders
    }

@router.get("/monthly")
def get_monthly_report(db: Session = Depends(get_db), current_admin: models.User = Depends(auth.get_current_admin)):
    local_now = datetime.now()
    utc_now = datetime.utcnow()
    offset = local_now - utc_now
    
    today_local = local_now.date()
    start_of_month_local = today_local.replace(day=1)
    start_of_period_local = datetime.combine(start_of_month_local, datetime.min.time())
    start_of_period_utc = start_of_period_local - offset
    
    orders = db.query(models.Order).filter(
        models.Order.created_at >= start_of_period_utc,
        models.Order.status != models.OrderStatus.CANCELLED
    ).all()
    
    total_sales = sum(order.total_amount for order in orders)
    total_orders = len(orders)
    
    # Calculate profit
    total_cost = 0
    for order in orders:
        for item in order.items:
            menu_item = db.query(models.MenuItem).filter(models.MenuItem.id == item.menu_item_id).first()
            if menu_item:
                total_cost += (menu_item.cost_price * item.quantity)
    
    profit = total_sales - total_cost
    
    return {
        "month": today_local.strftime("%B %Y"),
        "total_sales": total_sales,
        "total_orders": total_orders,
        "profit": profit
    }

@router.get("/weekly")
def get_weekly_report(db: Session = Depends(get_db), current_admin: models.User = Depends(auth.get_current_admin)):
    local_now = datetime.now()
    utc_now = datetime.utcnow()
    offset = local_now - utc_now
    
    today_local = local_now.date()
    # Start of week (Monday)
    start_of_week_local = today_local - timedelta(days=today_local.weekday())
    start_of_period_local = datetime.combine(start_of_week_local, datetime.min.time())
    start_of_period_utc = start_of_period_local - offset
    
    orders = db.query(models.Order).filter(
        models.Order.created_at >= start_of_period_utc,
        models.Order.status != models.OrderStatus.CANCELLED
    ).all()
    
    total_sales = sum(order.total_amount for order in orders)
    total_orders = len(orders)
    
    # Calculate profit
    total_cost = 0
    for order in orders:
        for item in order.items:
            menu_item = db.query(models.MenuItem).filter(models.MenuItem.id == item.menu_item_id).first()
            if menu_item:
                total_cost += (menu_item.cost_price * item.quantity)
    
    profit = total_sales - total_cost
    
    # Range string: e.g., "Apr 20 - Apr 26"
    end_of_week_local = start_of_week_local + timedelta(days=6)
    week_range = f"{start_of_week_local.strftime('%b %d')} - {end_of_week_local.strftime('%b %d')}"
    
    return {
        "week_range": week_range,
        "total_sales": total_sales,
        "total_orders": total_orders,
        "profit": profit
    }

@router.get("/item-performance")
def get_item_performance(
    date: Optional[str] = None, 
    db: Session = Depends(get_db), 
    current_admin: models.User = Depends(auth.get_current_admin)
):
    local_now = datetime.now()
    utc_now = datetime.utcnow()
    offset = local_now - utc_now
    
    if date:
        try:
            target_date_local = datetime.strptime(date, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD")
    else:
        target_date_local = local_now.date()
        
    start_of_day_local = datetime.combine(target_date_local, datetime.min.time())
    start_of_day_utc = start_of_day_local - offset
    end_of_day_utc = start_of_day_utc + timedelta(days=1)
    
    orders = db.query(models.Order).filter(
        models.Order.created_at >= start_of_day_utc,
        models.Order.created_at < end_of_day_utc,
        models.Order.status != models.OrderStatus.CANCELLED
    ).all()
    
    performance = {}
    
    # Initialize with all menu items to ensure they show up even with 0 orders
    menu_items = db.query(models.MenuItem).all()
    for mi in menu_items:
        performance[mi.id] = {
            "id": mi.id,
            "name": mi.name,
            "orders_count": 0,
            "revenue": 0.0,
            "cost_price": mi.cost_price,
            "price": mi.price,
            "profit_per_item": 0.0,
            "total_profit": 0.0
        }
        
    for order in orders:
        for item in order.items:
            if item.menu_item_id in performance:
                data = performance[item.menu_item_id]
                data["orders_count"] += item.quantity
                data["revenue"] += (item.price_at_order * item.quantity)
                data["total_profit"] += ((item.price_at_order - data["cost_price"]) * item.quantity)
            else:
                # Handle items no longer in database if any (unlikely with FKs but for safety)
                performance[item.menu_item_id] = {
                    "id": item.menu_item_id,
                    "name": f"Unknown Item #{item.menu_item_id}",
                    "orders_count": item.quantity,
                    "revenue": item.price_at_order * item.quantity,
                    "cost_price": 0.0,
                    "price": item.price_at_order,
                    "profit_per_item": item.price_at_order,
                    "total_profit": item.price_at_order * item.quantity
                }
    
    # Finalize calculations for accurate historical averages
    for item_id, data in performance.items():
        if data["orders_count"] > 0:
            # Profit per item is the total profit gained divided by the quantity sold
            data["profit_per_item"] = data["total_profit"] / data["orders_count"]
    
    return list(performance.values())

@router.get("/order-logs")
def get_order_logs(
    date: Optional[str] = None,
    db: Session = Depends(get_db),
    current_admin: models.User = Depends(auth.get_current_admin)
):
    """Returns detailed order logs including customer, item names, and timestamps. Supports date filtering."""
    query = db.query(models.Order)
    
    if date:
        try:
            # Handle local to UTC offset if needed, but for logs, simple date match is often enough
            # unless high precision is required across timezones.
            local_now = datetime.now()
            utc_now = datetime.utcnow()
            offset = local_now - utc_now
            
            target_date_local = datetime.strptime(date, "%Y-%m-%d").date()
            start_of_day_local = datetime.combine(target_date_local, datetime.min.time())
            start_of_day_utc = start_of_day_local - offset
            end_of_day_utc = start_of_day_utc + timedelta(days=1)
            
            query = query.filter(models.Order.created_at >= start_of_day_utc, models.Order.created_at < end_of_day_utc)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD")
            
    orders = query.order_by(models.Order.created_at.desc()).limit(200).all()
    
    logs = []
    for order in orders:
        logs.append({
            "id": order.id,
            "created_at": order.created_at,
            "customer_name": order.customer_name or order.customer.full_name,
            "customer_username": order.customer.username,
            "items": ", ".join([item.menu_item_name for item in order.items]),
            "total_amount": order.total_amount,
            "status": order.status
        })
    return logs

@router.get("/customer-analysis")
def get_customer_analysis(
    db: Session = Depends(get_db),
    current_admin: models.User = Depends(auth.get_current_admin)
):
    """Analyzes customer behavior over the last 3 months."""
    three_months_ago = datetime.utcnow() - timedelta(days=90)
    
    # Aggregating count and total spent per customer
    results = db.query(
        models.User.username,
        models.User.full_name,
        func.count(models.Order.id).label("total_orders"),
        func.sum(models.Order.total_amount).label("total_spent")
    ).join(models.Order, models.User.id == models.Order.customer_id)\
     .filter(models.Order.created_at >= three_months_ago, models.Order.status != models.OrderStatus.CANCELLED)\
     .group_by(models.User.id)\
     .order_by(func.sum(models.Order.total_amount).desc())\
     .all()
    
    analysis = []
    for username, full_name, total_orders, total_spent in results:
        analysis.append({
            "username": username,
            "full_name": full_name,
            "total_orders": total_orders,
            "total_spent": total_spent or 0.0
        })
    return analysis

