from sqlalchemy.orm import Session
from fastapi import HTTPException

from . import models
from . import schemas

def get_user(db: Session, user_id: int)->models.User|None:
    return db.query(models.User).filter(models.User.id==user_id).first()

def get_user_name(db:Session, username: str)-> models.User|None:
    return db.query(models.User).filter(models.User.username==username).first()

def create_user(db: Session, username: str, hashed_password: str):
    db_user=models.User(username=username, hashed_password=hashed_password)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user
    
def create_transfer(db: Session, sender_id: int, recipient:int, file: schemas.FileCreate):
    db_transfer=models.FileTransfer(sender_id=sender_id,recipient_id=recipient,filename=file.name,file_size=file.size,status='PENDING',message=file.message)
    db.add(db_transfer)
    db.commit()
    db.refresh(db_transfer)
    return db_transfer

def get_transfer(db: Session, public_id:str):
    return db.query(models.FileTransfer).filter(models.FileTransfer.public_id==public_id).first()

    #current tasks left
    #complete create transfer with pending option
    #





