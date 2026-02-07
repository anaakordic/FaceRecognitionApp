from sqlalchemy import Column, Integer, String, LargeBinary, DateTime, ForeignKey
from sqlalchemy.orm import declarative_base, relationship
from datetime import datetime

Base = declarative_base()

class Role(Base):
    __tablename__ = "roles"
    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True, nullable=False)
    members = relationship("Member", back_populates="role")


class Member(Base):
    __tablename__ = "members"
    id = Column(Integer, primary_key=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(200), unique=True, nullable=False)
    embedding = Column(LargeBinary, nullable=False)
    access_count = Column(Integer, default=0)
    last_seen = Column(DateTime)
    role_id = Column(Integer, ForeignKey("roles.id"))
    role = relationship("Role", back_populates="members")
    logs = relationship("AccessLog", back_populates="member")


class AccessLog(Base):
    __tablename__ = "access_logs"
    id = Column(Integer, primary_key=True)
    member_id = Column(Integer, ForeignKey("members.id"))
    accessed_at = Column(DateTime, default=datetime.utcnow)
    member = relationship("Member", back_populates="logs")