from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings

def setup_cors(app: FastAPI) -> None:
  
  CORSMiddleware(
    app=app,
    allow_origins=settings.cors_origins
  )