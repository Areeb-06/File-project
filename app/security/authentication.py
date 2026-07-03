
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer,OAuth2PasswordRequestForm
from pydantic import BaseModel
import bcrypt
from jose import jwt, JWTError
from datetime import datetime, timedelta, UTC
from app.sqldb.models import User
from sqlalchemy.orm import Session
from app.sqldb.crud import get_user_name
from app.sqldb.db import get_db
import os
from dotenv import load_dotenv

load_dotenv()

try:
    SECRET_KEY:str = os.environ["SECRET_KEY"]
except KeyError as e:
    raise RuntimeError(f"CRITICAL CONFIG ERROR: Missing key in .env: {e}")


ALGORITHM='HS256'
ACCESS_TOKEN_EXPIRE_MINUTES=30

oauth2_scheme= OAuth2PasswordBearer(tokenUrl="/login")

credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

def hash_password(password: str) -> str:
    password_bytes=password.encode('utf-8')
    salt=bcrypt.gensalt()
    hashed_bytes=bcrypt.hashpw(password_bytes,salt)
    return hashed_bytes.decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(
            plain_password.encode('utf-8'), 
            hashed_password.encode('utf-8')
        )
    except Exception:
        return False

def create_access_token(data: dict, expires_delta: timedelta|None=None):
    to_encode=data.copy()
    if expires_delta:
        expire=datetime.now(UTC)+expires_delta
    else:
        expire=datetime.now(UTC)+ timedelta(minutes=30)

    to_encode.update({"exp":expire})

    encoded_jwt=jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(db: Session=Depends(get_db), token: str = Depends(oauth2_scheme)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str|None = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    user = get_user_name(db, username=username)
    if user is None:
        raise credentials_exception
        
    return user