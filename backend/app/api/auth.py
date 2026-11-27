from datetime import datetime, timezone
from uuid import uuid4
from fastapi import APIRouter, HTTPException
from pymongo.errors import DuplicateKeyError
from app.db.mongo import get_db
from app.schemas.auth import LoginRequest, RefreshRequest, RegisterRequest
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)

router = APIRouter()


@router.post("/register")
async def register(data: RegisterRequest):
    db = get_db()
    email = data.email.lower().strip()

    existing_user = await db.users.find_one({"email": email})
    if existing_user:
        raise HTTPException(status_code=409, detail="Email is already registered")

    phone = data.phone.strip() if data.phone and data.phone.strip() else None
    if phone:
        existing_phone = await db.users.find_one({"phone": phone})
        if existing_phone:
            raise HTTPException(status_code=409, detail="Phone number is already registered")

    uid = str(uuid4())
    now = datetime.now(timezone.utc)
    full_name = data.full_name.strip()

    user_doc = {
        "_id": uid,
        "email": email,
        "password_hash": hash_password(data.password),
        "full_name": full_name,
        "role": data.role,
        "verified": True,
        "created_at": now,
        "updated_at": now,
    }
    if phone:
        user_doc["phone"] = phone

    try:
        await db.users.insert_one(user_doc)
    except DuplicateKeyError as e:
        if "phone" in str(e):
            raise HTTPException(status_code=409, detail="Phone number is already registered")
        raise HTTPException(status_code=409, detail="Email is already registered")

    access_token = create_access_token(uid, data.role)
    refresh_token = create_refresh_token(uid, data.role)

    return {
        "message": "Account created successfully",
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "role": data.role,
        "user_id": uid,
        "full_name": full_name,
    }


@router.post("/login")
async def login(data: LoginRequest):
    db = get_db()
    email = data.email.lower().strip()

    u = await db.users.find_one({"email": email})
    if not u or not verify_password(data.password, u["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email address or password")

    user_role = u.get("role", "patient")
    access_token = create_access_token(u["_id"], user_role)
    refresh_token = create_refresh_token(u["_id"], user_role)

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "role": user_role,
        "user_id": u["_id"],
        "full_name": u.get("full_name", ""),
    }


@router.post("/refresh")
async def refresh(data: RefreshRequest):
    p = decode_token(data.refresh_token)
    if not p or p.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    u = await get_db().users.find_one({"_id": p["sub"]})
    if not u:
        raise HTTPException(status_code=401, detail="User account not found")

    return {
        "access_token": create_access_token(u["_id"], u["role"]),
        "token_type": "bearer",
    }
