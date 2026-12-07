from sqlalchemy import Column, String, Text
from app.database.base import Base

class CompanySettings(Base):
    __tablename__ = "company_settings"
    id = Column(String, primary_key=True, default="main")
    description = Column(Text)
    main_expert = Column(String)
    
    # Данные для Таблицы 2 (Лицензия)
    license_number = Column(String, nullable=True)
    license_date = Column(String, nullable=True)
    license_org = Column(String, nullable=True)
    
    # Данные для Таблицы 3 (Лаборатория)
    lab_cert_number = Column(String, nullable=True)
    lab_cert_date = Column(String, nullable=True)
    lab_cert_org = Column(String, nullable=True)