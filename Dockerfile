FROM python:3.10-slim

WORKDIR /app

# Устанавливаем системные зависимости (нужны для Pillow и docx)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Копируем и ставим Python-зависимости
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копируем весь проект
COPY . .

# Hugging Face Spaces требует порт 7860 (Koyeb тоже можно настроить)
EXPOSE 7860

# Запускаем uvicorn
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860"]