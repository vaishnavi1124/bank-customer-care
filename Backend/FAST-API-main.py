# Customer-Care-Backend/main.py
import faulthandler, sys
faulthandler.enable() 
from dotenv import load_dotenv
load_dotenv()  # ✅ Load .env first so downstream imports see env vars

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
import os
from pathlib import Path
import sys
import asyncio

import time

# 🔧 Blacklist + schema bootstrap
from utils.token_revocation import is_revoked
from utils.db_init import ensure_db_schema, run_periodic_cleanup

# Import routers after .env (in case they read env)
from routes import auth, chat

import os



# Try to import ALLOWED_ORIGINS after .env is loaded
try:
    from config import ALLOWED_ORIGINS as CONFIG_ALLOWED_ORIGINS
except Exception:
    CONFIG_ALLOWED_ORIGINS = None


SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"

if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY not set. Add it to your .env")

app = FastAPI(
    title="Bank Customer Care API",
    description="FastAPI backend for customer authentication and chatbot integration.",
    version="1.0.0"
)


# ---------- CORS ----------
# .env example:
# FRONTEND_ORIGINS=http://localhost:5173,http://127.0.0.1:5173,https://app.example.com
raw_env_origins = os.getenv("FRONTEND_ORIGINS", "")
env_origins = [o.strip() for o in raw_env_origins.split(",") if o.strip()]

origins = (
    env_origins
    or CONFIG_ALLOWED_ORIGINS
    or ["http://localhost:5173", "http://127.0.0.1:5173"]
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,          # explicit origins required with allow_credentials=True
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],            # allow Authorization, Content-Type, etc.
    expose_headers=["Authorization"],
)

# ---------- Auth dependency ----------
security = HTTPBearer(auto_error=True)

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """
    Validates JWT and rejects revoked tokens.
    """
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Basic payload checks
    if payload.get("type") != "access" or "sub" not in payload or "customer_id" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Blacklist check (logout support)
    if is_revoked(payload.get("jti")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return payload

# ---------- Routes ----------
app.include_router(auth.router, prefix="/api", tags=["auth"])
app.include_router(chat.router, prefix="/api", tags=["chat"], dependencies=[Depends(get_current_user)])

# ---------- Startup tasks ----------
@app.on_event("startup")
async def startup():
    ensure_db_schema()  # creates revoked_tokens table if missing
    asyncio.create_task(run_periodic_cleanup(interval_seconds=3600))  # hourly cleanup
   
# ---------- Root ----------
@app.get("/")
def root():
    return {"message": "✅ Bank FastAPI Chatbot is running"}

# ❌ No manual @app.options handler — CORSMiddleware handles preflight.

