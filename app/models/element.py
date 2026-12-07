import uuid
from sqlalchemy import Column, String, ForeignKey
from sqlalchemy.orm import relationship
from app.database.base import Base

class ObjectElement(Base):
    __tablename__ = "object_elements"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    report_id = Column(String, ForeignKey("reports.id"))
    
    title = Column(String) # Название (Трубопровод Ду300)
    characteristic = Column(String) # Характеристика (300 п.м.)
    
    report = relationship("Report", back_populates="elements")