from sqlalchemy import Column, Integer, String, LargeBinary, Boolean
from sqlalchemy.orm import declarative_base

Base = declarative_base()

class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    embedding = Column(LargeBinary, nullable=False)
    access_count = Column(Integer, default=0, nullable=False)
    is_admin = Column(Boolean, default=False)
