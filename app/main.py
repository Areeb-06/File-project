# app/main.py
from fastapi import FastAPI
from app.api.end_points import router as api_router
from app.sqldb.db import engine,Base
from fastapi.middleware.cors import CORSMiddleware

Base.metadata.create_all(bind=engine)

app = FastAPI(title="File Transfer API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Or your specific ["http://localhost:5173"]
    allow_credentials=True,
    allow_methods=["*"], # 🌟 This explicitly allows OPTIONS, POST, PUT, etc.
    allow_headers=["*"],
)

app.include_router(api_router)