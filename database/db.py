from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.models import Base, Employee, AccessLog
from datetime import datetime
import numpy as np

engine = create_engine("sqlite:///employees.db", echo=False)
Session = sessionmaker(bind=engine)

def init_db():
    Base.metadata.create_all(engine)


def save_person(first_name, last_name, age, gender, race, embedding):
    session = Session()
    try:
        emp = Employee(
            first_name=first_name,
            last_name=last_name,
            age=age,
            gender=gender,
            race=race,
            embedding=embedding.astype(np.float32).tobytes()
        )
        session.add(emp)
        session.commit()
        session.refresh(emp)  
        return emp 
    except Exception as e:
        session.rollback()
        raise e
    finally:
        session.close()


def get_all_people():
    session = Session()
    try:
        people = session.query(Employee).all()
        return people
    finally:
        session.close()


def get_person_by_id(user_id):
    session = Session()
    try:
        person = session.query(Employee).get(user_id)
        return person
    finally:
        session.close()


def increment_access_count(user_id):
    session = Session()
    try:
        person = session.query(Employee).get(user_id)
        if person:
            person.access_count += 1
            person.last_seen = datetime.utcnow()
            session.commit()
            return person.id
        return None
    finally:
        session.close()


def log_access(employee_id):
    session = Session()
    try:
        log = AccessLog(
            employee_id=employee_id,
            accessed_at=datetime.utcnow()
        )
        session.add(log)
        session.commit()
    except Exception as e:
        session.rollback()
        raise e
    finally:
        session.close()
