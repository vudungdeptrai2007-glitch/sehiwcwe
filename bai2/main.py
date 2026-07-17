from fastapi import FastAPI

from database import Base, engine
from routers import router

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Workshop Management API",
    version="1.0.0"
)

app.include_router(router)