import uuid
from sqlalchemy import Column, String, Text, ForeignKey
from sqlalchemy.orm import relationship
from app.database.base import Base

class Measurement(Base):
    __tablename__ = "measurements"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    report_id = Column(String, ForeignKey("reports.id"))
    
    control_type = Column(String) # ВИК, УЗТ, Твердометрия
    node_name = Column(String) # Узел/деталь
    defect_description = Column(Text) # Текст замечания
    norm_reference = Column(String) # Пункт НПА (заполнится ИИ)
    photo_path = Column(String) # Путь к фото
    
    # Флаг: включать ли фото в раздел 9 (Фотоматериалы)
    # По умолчанию "true" (включаем все фото)
    is_included_in_photos = Column(String, default="true") 
    
    report = relationship("Report", back_populates="measurements")