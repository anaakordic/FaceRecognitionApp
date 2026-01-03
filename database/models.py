from sqlalchemy.orm import declarative_base, mapped_column
from sqlalchemy import Integer, String, LargeBinary
from database.db import engine

Base = declarative_base()

class Person(Base):
    __tablename__ = "persons"

    id = mapped_column(Integer, primary_key=True)
    name = mapped_column(String)
    embedding = mapped_column(LargeBinary)

Base.metadata.create_all(engine)
