from pydantic import BaseModel, Field
from fastapi import Form
from datetime import datetime
from typing import Annotated

class UserBase(BaseModel):
    username: str

class UserCreate(UserBase):
    password: str

class UserResponse(UserBase):
    is_active:bool

    model_config={
        "from_attributes": True
    }

class FileBase(BaseModel):
    name:str
    size: float
    message:str|None

class FileCreate(FileBase):
    pass

class FileResponse(FileBase):
    status: str
    uploaded_at: datetime

    model_config={
        "from_attributes": True
    }

class FileTransferBase(BaseModel):
    recipient_name: str
    message: str | None=None

class FileTransferCreate(FileTransferBase):
    id: int
    status: str
    fileinfo : FileCreate

class FileTransferResponse(BaseModel):
    public_id: str
    message: str|None=None
    url: str|None=None
    
    sender: UserResponse
    recipient: UserResponse
    
    model_config = {"from_attributes": True}


