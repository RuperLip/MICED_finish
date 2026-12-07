import uuid
from sqlalchemy import Column, String, ForeignKey
from sqlalchemy.orm import relationship
from app.database.base import Base

class Schematic(Base):
    __tablename__ = "schematics"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    report_id = Column(String, ForeignKey("reports.id"))
    
    title = Column(String) # Название схемы
    photo_path = Column(String) # Путь к файлу (используем то же поле, что и для фото)
    
    report = relationship("Report", back_populates="schematics")