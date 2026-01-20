from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.models import Base, Employee, AccessLog
from datetime import datetime

engine = create_engine("sqlite:///employees.db", echo=False)
Session = sessionmaker(bind=engine)

def init_db():
    Base.metadata.create_all(engine)

def save_person(name, embedding):
    session = Session()
    try:
        emp = Employee(
            name=name,
            embedding=embedding.tobytes(),
            access_count=0
        )
        session.add(emp)
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

def get_all_people():
    session = Session()
    people = session.query(Employee).all()
    session.close()
    return people

def get_person_by_name(name):
    session = Session()
    person = session.query(Employee).filter(Employee.name == name).first()
    session.close()
    return person

def increment_access_count_by_name(name):
    session = Session()
    try:
        person = session.query(Employee).filter(Employee.name == name).first()
        if person:
            person.access_count += 1
            person.last_seen = datetime.utcnow()
            session.commit()
            return person.id
    except Exception as e:
        session.rollback()
        print(f"[DB ERROR] {e}")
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
