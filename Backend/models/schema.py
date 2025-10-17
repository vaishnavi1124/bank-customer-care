# 📂 File: models/schema.py

from pydantic import BaseModel

class LoginRequest(BaseModel):
    username: str
    password: str




class ForgotPasswordRequest(BaseModel):
    customer_id: str
    dob: str  # must match 'YYYY-MM-DD' format exactly



class ResetPasswordRequest(BaseModel):
    customer_id: int
    otp: str
    new_password: str

class ChatRequest(BaseModel):
    query: str
    customer_id: int


