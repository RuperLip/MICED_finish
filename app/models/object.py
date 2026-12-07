import uuid
from sqlalchemy import Column, String
from app.database.base import Base

class Object(Base):
    __tablename__ = "objects"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    customer = Column(String, nullable=False)
    customer_address = Column(String, nullable=True) # Адрес заказчика
    
    name = Column(String, nullable=False)
    object_address = Column(String, nullable=True)   # <--- НОВОЕ ПОЛЕ: Адрес объекта
    workshop = Column(String, nullable=True)         # Цех
    obj_type = Column(String, nullable=True)