import os
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from app.database.db import engine
from app.database.base import Base
from app.config import STATIC_DIR, APP_NAME
from app.api import pages, actions

# Создаем таблицы при запуске
Base.metadata.create_all(bind=engine)

# Создаем приложение ОДИН раз
app = FastAPI(title=APP_NAME)

# Добавляем middleware для сессий (строго после app = FastAPI)
app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv("MICED_SECRET_KEY", "dev-key-change-me-in-production")
)

# Подключаем статику
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# Подключаем роуты
app.include_router(pages.router)
app.include_router(actions.router)