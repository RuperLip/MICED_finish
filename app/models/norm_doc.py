import uuid
from sqlalchemy import Column, String, DateTime
from sqlalchemy.sql import func
from app.database.base import Base

class NormativeDocument(Base):
    __tablename__ = "normative_documents"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String, nullable=False) # Например: "ФНП №536"
    file_path = Column(String, nullable=True) # Путь к загруженному файлу
    version = Column(String, default="1.0") # Версия документа
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())