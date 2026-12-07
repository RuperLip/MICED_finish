import uuid
from sqlalchemy import Column, String, ForeignKey, DateTime, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database.base import Base

class Report(Base):
    __tablename__ = "reports"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    report_number = Column(String, unique=True, nullable=False)
    
    object_id = Column(String, ForeignKey("objects.id"))
    norm_doc_id = Column(String, ForeignKey("normative_documents.id"))
    
    # Поля для выбора экспертов
    expert_1_id = Column(String, ForeignKey("experts.id"), nullable=True)
    expert_2_id = Column(String, ForeignKey("experts.id"), nullable=True)
    expert_3_id = Column(String, ForeignKey("experts.id"), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Поля для выводов
    conclusion_text = Column(Text, nullable=True)
    tv_conclusion_text = Column(Text, nullable=True)
    
    # Поля для рабочих параметров объекта (Таблица 7)
    working_environment = Column(String, nullable=True)
    pressure = Column(String, nullable=True)
    temp_low = Column(String, nullable=True)
    temp_high = Column(String, nullable=True)
    object_purpose = Column(String, nullable=True)
    operation_mode = Column(String, nullable=True)
    
    # Связи
    object = relationship("Object")
    norm_doc = relationship("NormativeDocument")
    measurements = relationship("Measurement", back_populates="report", cascade="all, delete-orphan")
    elements = relationship("ObjectElement", back_populates="report", cascade="all, delete-orphan")
    schematics = relationship("Schematic", back_populates="report", cascade="all, delete-orphan")
    
    # Связи для экспертов
    expert_1 = relationship("Expert", foreign_keys=[expert_1_id])
    expert_2 = relationship("Expert", foreign_keys=[expert_2_id])
    expert_3 = relationship("Expert", foreign_keys=[expert_3_id])

    # Реквизиты договора
    contract_number = Column(String, nullable=True) # Номер договора
    contract_date = Column(String, nullable=True)   # Дата договора (просто строка, например "10.01.2025")