# # Customer-Care-Backend\routes\auth.py
# from fastapi import APIRouter, HTTPException
# from db.mysql_conn import get_db_connection
# from models.schema import (LoginRequest, ForgotPasswordRequest, ResetPasswordRequest)
# from datetime import datetime, timedelta
# import bcrypt
# from jose import jwt
# import os
# from dotenv import load_dotenv

# load_dotenv()

# SECRET_KEY = os.getenv("SECRET_KEY")
# ALGORITHM = "HS256"

# def create_token(data):
#     to_encode = data.copy()
#     expire = datetime.utcnow() + timedelta(days=1)
#     to_encode.update({"exp": expire})
#     return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

# router = APIRouter()

# @router.post("/login")
# def login_user(req: LoginRequest):
#     print(f"🔐 Login attempt for username: {req.username}")

#     conn = get_db_connection()
#     cursor = conn.cursor(dictionary=True)

#     cursor.execute("SELECT * FROM authentication WHERE username = %s AND is_verified = 1", (req.username,))
#     user = cursor.fetchone()

#     if not user:
#         print(f"❌ Login failed: user not found or not verified ({req.username})")
#         raise HTTPException(status_code=404, detail="User not found or not verified")

#     if not bcrypt.checkpw(req.password.encode("utf-8"), user["password_hash"].encode("utf-8")):
#         print(f"❌ Login failed: incorrect password for {req.username}")
#         raise HTTPException(status_code=401, detail="Incorrect password")

#     cursor.execute("UPDATE authentication SET last_login = %s WHERE username = %s", (datetime.now(), req.username))
#     conn.commit()

#     cursor.close()
#     conn.close()

#     print(f"✅ Login successful for user: {req.username}")

#     token = create_token({
#         "sub": user["username"],
#         "customer_id": user["customer_id"]
#     })

#     return {
#         "token": token,
#         "customer_id": user["customer_id"],
#         "username": user["username"],
#         "bank_name": user.get("bank_name", "Secure Bank")
#     }

# @router.post("/forgot-password")
# def forgot_password(req: ForgotPasswordRequest):
#     print("📩 Forgot Password Request Body:", req.dict())

#     conn = get_db_connection()
#     cursor = conn.cursor(dictionary=True)

#     try:
#         print("🔍 Running SQL query for customer_id and dob...")
#         cursor.execute(
#             "SELECT customer_id FROM customer WHERE customer_id = %s AND dob = %s",
#             (req.customer_id, req.dob)
#         )
#         customer = cursor.fetchone()
#         print("🎯 Query result:", customer)

#         if not customer:
#             print("❌ No match found for provided customer ID and DOB.")
#             raise HTTPException(status_code=404, detail="Customer ID or DOB does not match")

#         otp = "123456"
#         cursor.execute("UPDATE authentication SET otp = %s WHERE customer_id = %s", (otp, req.customer_id))
#         conn.commit()
#         print("✅ OTP updated successfully in DB.")

#         return {"message": "OTP sent to your registered contact."}
#     finally:
#         cursor.close()
#         conn.close()

# @router.post("/reset-password")
# def reset_password(req: ResetPasswordRequest):
#     print(f"🔁 Reset password requested for customer_id={req.customer_id} with OTP={req.otp}")

#     conn = get_db_connection()
#     cursor = conn.cursor()

#     cursor.execute("SELECT auth_id FROM authentication WHERE customer_id = %s AND otp = %s", (req.customer_id, req.otp))
#     result = cursor.fetchone()

#     if not result:
#         print(f"❌ Invalid OTP for customer_id={req.customer_id}")
#         raise HTTPException(status_code=400, detail="Invalid OTP")

#     hashed = bcrypt.hashpw(req.new_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

#     cursor.execute("""
#         UPDATE authentication
#         SET password_hash = %s, otp = NULL, is_verified = 1
#         WHERE customer_id = %s
#     """, (hashed, req.customer_id))
#     conn.commit()

#     cursor.close()
#     conn.close()

#     print(f"✅ Password reset successful for customer_id={req.customer_id}")
#     return {"message": "✅ Password reset successful. You can now log in."}

# Customer-Care-Backend/routes/auth.py
from fastapi import APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPAuthorizationCredentials
from db.mysql_conn import get_db_connection
from models.schema import (LoginRequest, ForgotPasswordRequest, ResetPasswordRequest)
from datetime import datetime, timedelta, timezone
import bcrypt
from jose import jwt
import os
from dotenv import load_dotenv
from uuid import uuid4

from utils.security import require_user, bearer_scheme
from utils.token_revocation import revoke_jti
from utils.token_revocation import revoke_jti

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"

if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY not set. Add it to your environment (.env).")

def create_access_token(data: dict, expires_minutes: int = 60) -> str:
    to_encode = data.copy()
    now = datetime.now(timezone.utc)
    exp = now + timedelta(minutes=expires_minutes)
    to_encode.update({
        "exp": exp,
        "type": "access",
        "jti": str(uuid4())
    })
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

router = APIRouter()

@router.post("/login")
def login_user(req: LoginRequest):
    print(f"🔐 Login attempt for username: {req.username}")

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM authentication WHERE username = %s AND is_verified = 1", (req.username,))
    user = cursor.fetchone()

    if not user:
        print(f"❌ Login failed: user not found or not verified ({req.username})")
        raise HTTPException(status_code=404, detail="User not found or not verified")

    if not bcrypt.checkpw(req.password.encode("utf-8"), user["password_hash"].encode("utf-8")):
        print(f"❌ Login failed: incorrect password for {req.username}")
        raise HTTPException(status_code=401, detail="Incorrect password")

    cursor.execute("UPDATE authentication SET last_login = %s WHERE username = %s", (datetime.now(), req.username))
    conn.commit()

    cursor.close()
    conn.close()

    print(f"✅ Login successful for user: {req.username}")

    token = create_access_token({
        "sub": user["username"],
        "customer_id": user["customer_id"],
        "bank_name": user.get("bank_name", "Secure Bank"),
    }, expires_minutes=60)  # adjust as needed

    return {
        "token": token,
        "customer_id": user["customer_id"],
        "username": user["username"],
        "bank_name": user.get("bank_name", "Secure Bank")
    }

@router.post("/logout", status_code=status.HTTP_200_OK)
def logout(user = Depends(require_user)):
    """
    Revoke the current access token (blacklist by jti).
    Client should also clear local storage/cookies after this call.
    """
    try:
        jti = user.get("jti")
        exp = user.get("exp")

        if not jti or exp is None:
            raise HTTPException(status_code=400, detail="Malformed token")

        # ensure exp is int (some JWT libs may give float)
        try:
            exp_int = int(exp)
        except (TypeError, ValueError):
            raise HTTPException(status_code=400, detail="Invalid exp in token")

        revoke_jti(jti, exp_int)  # idempotent if you used INSERT IGNORE in SQL
        return {"message": "✅ Logged out successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/forgot-password")
def forgot_password(req: ForgotPasswordRequest):
    print("📩 Forgot Password Request Body:", req.dict())

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        print("🔍 Running SQL query for customer_id and dob...")
        cursor.execute(
            "SELECT customer_id FROM customer WHERE customer_id = %s AND dob = %s",
            (req.customer_id, req.dob)
        )
        customer = cursor.fetchone()
        print("🎯 Query result:", customer)

        if not customer:
            print("❌ No match found for provided customer ID and DOB.")
            raise HTTPException(status_code=404, detail="Customer ID or DOB does not match")

        otp = "123456"
        cursor.execute("UPDATE authentication SET otp = %s WHERE customer_id = %s", (otp, req.customer_id))
        conn.commit()
        print("✅ OTP updated successfully in DB.")

        return {"message": "OTP sent to your registered contact."}
    finally:
        cursor.close()
        conn.close()

@router.post("/reset-password")
def reset_password(req: ResetPasswordRequest):
    print(f"🔁 Reset password requested for customer_id={req.customer_id} with OTP={req.otp}")

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT auth_id FROM authentication WHERE customer_id = %s AND otp = %s", (req.customer_id, req.otp))
    result = cursor.fetchone()

    if not result:
        print(f"❌ Invalid OTP for customer_id={req.customer_id}")
        raise HTTPException(status_code=400, detail="Invalid OTP")

    hashed = bcrypt.hashpw(req.new_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    cursor.execute("""
        UPDATE authentication
        SET password_hash = %s, otp = NULL, is_verified = 1
        WHERE customer_id = %s
    """, (hashed, req.customer_id))
    conn.commit()

    cursor.close()
    conn.close()

    print(f"✅ Password reset successful for customer_id={req.customer_id}")
    return {"message": "✅ Password reset successful. You can now log in."}
