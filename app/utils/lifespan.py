import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI

from app.services.scheduler import create_scheduler
from app.db.session import async_session_maker
from app.services.parser import parse_and_store

logger = logging.getLogger(__name__)

async def _run_parse_job() -> None:
    try:
        async with async_session_maker() as session:
            await parse_and_store(session)
    except Exception as exc:
        logger.exception("Ошибка фонового парсинга: %s", exc)

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    logger.info("Запуск приложения")
    await _run_parse_job()
    _scheduler = create_scheduler(_run_parse_job)
    _scheduler.start()

    yield

    logger.info("Остановка приложения")
    if _scheduler:
        _scheduler.shutdown(wait=False)