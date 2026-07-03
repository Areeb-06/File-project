from fastapi import APIRouter, HTTPException, Depends,Body, Header, status, Form
from typing import Annotated
from pydantic import BaseModel
from sqlalchemy.orm import Session
from fastapi.security import OAuth2PasswordRequestForm
import re

from app.sqldb import crud, models, schemas
from app.sqldb.db import get_db 
from app.security.authentication import create_access_token, get_current_user, hash_password, verify_password
from app.utils.s3_storage import generate_upload_url, generate_download_url


router=APIRouter()

DBDependency = Annotated[Session, Depends(get_db)]

#authentication endpoints

@router.post("/register", response_model=schemas.UserResponse, status_code=201, tags=['authentication'])
def register_user(
    db: DBDependency, 
    username: str = Form(...),
    password: str = Form(...)
):
    #input validation
    if not re.match(r"^[\w@]+$", username):
            raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username can only contain alphanumeric characters, underscores, and @"
            )
    
    if len(username) > 30:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username must be 30 characters or less"
        )
    
    if len(password) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 8 characters long"
        )

    new_user= crud.get_user_name(db, username)
    if new_user:
        raise HTTPException(status_code=400, detail="Username taken")
    
    hashed=hash_password(password)
    new_user=crud.create_user(db,username, hashed)
    return new_user

@router.post("/login",status_code=200, tags=['authentication'])
async def login(db:DBDependency, form_data: OAuth2PasswordRequestForm=Depends()):
    
    dbuser=crud.get_user_name(db, form_data.username)

    if not dbuser or not verify_password(form_data.password, dbuser.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Incorrect Username or Password"
        )
    
    access_token=create_access_token(data={"sub": dbuser.username})
    return {"access_token": access_token, "token_type" : "bearer"}


# Transfer endpoints

@router.post("/make-transfer", response_model=schemas.FileTransferResponse, status_code=201)
async def transfer_file(
    username: Annotated[str, Form(description="File Recipient username")],
    filename: Annotated[str, Form(max_length=50)],
    filesize: Annotated[float, Form()],
    Note: Annotated[str, Form(max_length=200)],
    db: DBDependency,
    sender: models.User=Depends(get_current_user)):

    user_db=crud.get_user_name(db, username)

    file=schemas.FileCreate(name=filename,size=filesize,message=Note)

    if not user_db or not sender:
        raise HTTPException(status_code=404, detail="User not found")
            
    user_db_id=user_db.id
    transfer=crud.create_transfer(db, sender.id, user_db_id, file)

    if not transfer:
        raise HTTPException(status_code=404, detail="Transfer not yet initiated")
    storage_key=f"transfers/{transfer.public_id}/{filename}"

    transfer.storage_key=storage_key
    db.commit()

    upload_url= generate_upload_url(storage_key)




    if not upload_url:
        raise HTTPException(status_code=500, detail="Internal server error try again later")
    
    return schemas.FileTransferResponse(
        public_id=transfer.public_id,
        url=upload_url,
        message=Note,
        sender=schemas.UserResponse.model_validate(sender),
        recipient=schemas.UserResponse.model_validate(user_db)
    )
    
        
@router.patch("/transfercomplete", status_code=200)
async def confirm_upload(
    transfer_id:Annotated[str, Body()],
    db: DBDependency, 
    sender: models.User=Depends(get_current_user)):

    transfer = db.query(models.FileTransfer).filter(
        models.FileTransfer.public_id == transfer_id
    ).first()

    if not transfer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Transfer log transaction not found or unauthorized access"
        )
    
    if transfer.status == "UPLOADED":
        return {"status": "already_confirmed", "message": "This file transfer is already active."}
    
    transfer.status = "UPLOADED"
    db.commit()

    return {
        "status": "success", 
        "message": "File transfer successfully verified and marked as uploaded."
    }

@router.get("/download-transfer/{public_id}", response_model=schemas.FileTransferResponse, status_code=200)
async def get_transfer(
    public_id: str,
    db: DBDependency,
    user: models.User=Depends(get_current_user),
):
    if not user:
        raise HTTPException(status_code=404, detail="user not found")
    
    transfer=crud.get_transfer(db=db, public_id=public_id)

    if not transfer:
       raise HTTPException(status_code=404, detail="No transfer record found")
    
    if user.id!=transfer.sender_id and user.id!=transfer.recipient_id:
        raise HTTPException(status_code=401, detail="You are not authorised to access this file")
    
    object_key=f"{transfer.storage_key}"
    
    download_url=generate_download_url(object_key=object_key)

    sender=crud.get_user(db, transfer.sender_id)

    if not sender:
        raise HTTPException(status_code=404, detail="The sender doesnt exist, no transfers")
    
    if user.id == transfer.recipient_id and transfer.status != "VIEWED":
        transfer.status = "VIEWED"
        db.commit()

    return schemas.FileTransferResponse(
        public_id=transfer.public_id,
        message=transfer.message,
        url=download_url,
        sender=schemas.UserResponse.model_validate(sender),
        recipient=schemas.UserResponse.model_validate(user)
    )

@router.patch("/transfer-cleanup", status_code=200)
async def cleanup(
    transfer_id:Annotated[str, Form(description="Public id tracking transfer")],
    db: DBDependency,
    current_user: models.User=Depends(get_current_user)
):
    transfer=crud.get_transfer(db, transfer_id)
    if not transfer:
        return HTTPException(status_code=404, detail="File not found")
    
    if current_user.id!=transfer.recipient_id:
        raise HTTPException(status_code=403, detail="You are not authorised to cleanup this file")
    
    transfer.status="DOWNLOADED"
    db.commit()

    return {"status": "success", "message": "Action Successful"}
    

@router.get("/transfers-inbox", response_model=list[schemas.FileTransferResponse])
async def get_inbox(current_user: models.User=Depends(get_current_user)):
    return [schemas.FileTransferResponse.model_validate(transfer) for transfer in current_user.incoming]

@router.get("/transfers-outbox", response_model=list[schemas.FileTransferResponse])
async def get_outbox(current_user: models.User=Depends(get_current_user)):
    return [schemas.FileTransferResponse.model_validate(transfer) for transfer in current_user.outgoing]
    
