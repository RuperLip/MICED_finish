from sqlalchemy.orm import declarative_base

Base = declarative_base()

# Импортируем все модели сюда, чтобы SQLAlchemy их "увидела" при создании таблиц
from app.models.user import User
from app.models.norm_doc import NormativeDocument
from app.models.object import Object
from app.models.report import Report
from app.models.measurement import Measurement
from app.models.expert import Expert
from app.models.element import ObjectElement
from app.models.company import CompanySettings
from app.models.schematic import Schematic