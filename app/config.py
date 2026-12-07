import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "app" / "static"
UPLOAD_DIR = STATIC_DIR / "uploads"
TEMPLATES_DIR = BASE_DIR / "app" / "templates"

# Создаем папки, если их нет
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(UPLOAD_DIR / "photos", exist_ok=True)
os.makedirs(UPLOAD_DIR / "docs", exist_ok=True)

# Настройки БД
SQLALCHEMY_DATABASE_URL = f"sqlite:///{BASE_DIR}/miced.db"

APP_NAME = "MICED | Экспертиза ПБ"