import logging

from fastapi import FastAPI

from app.api.v1.router import api_router
from app.core.logging import setup_logging
from app.utils import lifespan, setup_cors

logger = logging.getLogger(__name__)

app = FastAPI(
  title="Selectel Vacancies API",
  lifespan=lifespan
)
app.include_router(api_router)

setup_cors(app)

setup_logging()
