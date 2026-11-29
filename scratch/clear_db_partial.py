
from backend import models, database

def clear_data():
    db = database.SessionLocal()
    try:
        print("Clearing order_items...")
        db.query(models.OrderItem).delete()
        
        print("Clearing feedback...")
        db.query(models.Feedback).delete()
        
        print("Clearing orders...")
        db.query(models.Order).delete()
        
        print("Clearing customers (all users except admin)...")
        # Keep only the 'admin' user
        db.query(models.User).filter(models.User.username != 'admin').delete()
        
        db.commit()
        print("Database cleared successfully (except menu_items and admin user).")
    except Exception as e:
        print(f"Error clearing database: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    clear_data()
