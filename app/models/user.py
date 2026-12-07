import uuid
from sqlalchemy import Column, String
from app.database.base import Base

class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    login = Column(String, unique=True, index=True, nullable=False)
    role = Column(String, default="EXPERT") # EXPERT, ADMIN