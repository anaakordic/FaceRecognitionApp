from sqlalchemy.orm import declarative_base
from sqlalchemy import Column, Integer, String, Boolean, LargeBinary, DateTime

Base = declarative_base()

class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True)

    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)
    age = Column(Integer)
    gender = Column(String)
    race = Column(String)

    embedding = Column(LargeBinary, nullable=False)

    access_count = Column(Integer, default=0)
    is_admin = Column(Boolean, default=False)
    last_seen = Column(DateTime, default=None)


class AccessLog(Base):
    __tablename__ = "access_log"

    id = Column(Integer, primary_key=True)
    employee_id = Column(Integer, nullable=False)
    accessed_at = Column(DateTime, nullable=False)

