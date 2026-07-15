# app/main.py
from fastapi import FastAPI
from app.api.end_points import router as api_router
from app.sqldb.db import engine,Base
from fastapi.middleware.cors import CORSMiddleware

Base.metadata.create_all(bind=engine)

app = FastAPI(title="File Transfer API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[], 
    allow_credentials=True,
    allow_methods=["GET, PUT, PATCH, POST"],
    allow_headers=["*"],
)

app.include_router(api_router)

if __name__ == "__main__":
    import uvicorn
    # Make sure host is "0.0.0.0" so it listens outside the container!
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=False)