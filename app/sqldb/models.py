from enum import Enum
from datetime import datetime
from typing import List, Optional
from sqlalchemy import BigInteger, Boolean, ForeignKey, String, Text, DateTime, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from .db import Base
import uuid


class FileStatus(str, Enum):
    UPLOADING = 'UPLOADING'
    UPLOADED = 'UPLOADED'
    SENT = 'SENT'
    DOWNLOADED = 'DOWNLOADED'
    DELETED = 'DELETED'

class User(Base):
    __tablename__ = 'user'
    
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)

    outgoing: Mapped[List["FileTransfer"]] = relationship(
        "FileTransfer", 
        foreign_keys="FileTransfer.sender_id", 
        back_populates="sender", 
        lazy='select'
    )
    incoming: Mapped[List["FileTransfer"]] = relationship(
        "FileTransfer", 
        foreign_keys="FileTransfer.recipient_id", 
        back_populates="recipient", 
        lazy='select'
    )

class FileTransfer(Base):
    __tablename__ = 'file_transfer'
    
    id: Mapped[int] = mapped_column(primary_key=True)
    public_id: Mapped[str] = mapped_column(String(36), default=lambda: str(uuid.uuid4()), unique=True, index=True)
    sender_id: Mapped[int] = mapped_column(ForeignKey('user.id', ondelete='CASCADE'), index=True)
    recipient_id: Mapped[int] = mapped_column(ForeignKey('user.id', ondelete='CASCADE'), index=True)
    
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_size: Mapped[float] = mapped_column(BigInteger, nullable=False) 
    storage_key: Mapped[str] = mapped_column(String(500), nullable=True, unique=True)
    
    status: Mapped[str] = mapped_column(String(20), default="PENDING", index=True)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)
    message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    sender: Mapped["User"] = relationship("User", foreign_keys=[sender_id], back_populates="outgoing")
    recipient: Mapped["User"] = relationship("User", foreign_keys=[recipient_id], back_populates="incoming")