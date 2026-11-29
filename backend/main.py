from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, Response
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from dotenv import load_dotenv
import os

load_dotenv() # Load environment variables from .env file

from . import models, database
from .routers import auth, menu, orders, reports, feedback



# Seed default admin user
def seed_admin():
    db = database.SessionLocal()
    try:
        # Check by username to be more certain
        admin = db.query(models.User).filter(models.User.username == "admin").first()
        if not admin:
            print("Seeding default admin user...")
            from .auth import get_password_hash
            admin_user = models.User(
                username="admin",
                full_name="Administrator",
                hashed_password=get_password_hash("admin123"),
                role=models.UserRole.ADMIN
            )
            db.add(admin_user)
            db.commit()
            print("SUCCESS: Default admin created (admin / admin123)")
        else:
            print(f"Admin user already exists: {admin.username}")
            # Ensure it has the ADMIN role
            if admin.role != models.UserRole.ADMIN:
                admin.role = models.UserRole.ADMIN
                db.commit()
                print("Updated existing 'admin' user to ADMIN role.")
    except Exception as e:
        print(f"Error seeding admin user: {e}")
        db.rollback()
    finally:
        db.close()

# seed_admin()  # Removed from top-level to run in startup event instead

app = FastAPI(title="Digicafe API")

@app.on_event("startup")
async def startup_event():
    # Create database tables and seed admin user
    models.Base.metadata.create_all(bind=database.engine)
    seed_admin()

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# No-cache middleware to prevent 304 Not Modified for static files during development
class NoCacheMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response

app.add_middleware(NoCacheMiddleware)

from fastapi.staticfiles import StaticFiles
static_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
if not os.path.exists(static_path):
    os.makedirs(static_path)
app.mount("/static", StaticFiles(directory=static_path), name="static")

# Include routers
app.include_router(auth.router, prefix="/api")
app.include_router(menu.router, prefix="/api")
app.include_router(orders.router, prefix="/api")
app.include_router(reports.router, prefix="/api")
app.include_router(feedback.router, prefix="/api")

@app.get("/")
async def root():
    frontend_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend", "index.html")
    return FileResponse(frontend_path)

@app.get("/api/health")
async def health():
    return {"status": "healthy"}

# Mount the rest of the frontend files
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend")
if os.path.exists(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir), name="frontend")
else:
    print(f"WARNING: Frontend directory not found at {frontend_dir}")
