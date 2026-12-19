import uuid
from sqlalchemy import Column, String
from app.database.base import Base

class Expert(Base):
    __tablename__ = "experts"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    full_name = Column(String, nullable=False)
    role = Column(String, nullable=True)
    certificate = Column(String, nullable=True)
    certificate_until = Column(String, nullable=True) # Срок действия
    area = Column(String, nullable=True)             # Область аттестации
    
    # Тип специалиста: "EPB" (Эксперт ПБ) или "NK" (Специалист НК)
    expert_type = Column(String, default="EPB")              # Область аттестации (ДОБАВИТЬ)
    issued_by = Column(String, nullable=True)  # Кем выдано удостоверение