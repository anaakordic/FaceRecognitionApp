from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.models import Base, Member, AccessLog, Role
from datetime import datetime
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload
import numpy as np

engine = create_engine("sqlite:///members.db", echo=False)
Session = sessionmaker(bind=engine)

def init_db():
    Base.metadata.create_all(engine)
    
def init_roles():
    session = Session()
    try:
        if not session.query(Role).filter_by(name="admin").first():
            session.add(Role(name="admin"))
        if not session.query(Role).filter_by(name="user").first():
            session.add(Role(name="user"))
        session.commit()
    finally:
        session.close()



def save_person(first_name, last_name, email, embedding, role_id=None):
    session = Session()
    try:
        emp = Member(
            first_name=first_name,
            last_name=last_name,
            email=email.lower(),
            embedding=embedding.astype(np.float32).tobytes(),
            role_id=role_id
        )
        session.add(emp)
        session.commit()
        session.refresh(emp)
        emp.role 
        return emp
    except IntegrityError:
        session.rollback()
        raise ValueError("Email već postoji")
    finally:
        session.close()



def get_all_people():
    session = Session()
    try:
        return session.query(Member).all()
    finally:
        session.close()


def get_person_by_id(user_id):
    session = Session()
    try:
        person = session.query(Member)\
                        .options(joinedload(Member.role))\
                        .filter(Member.id == user_id)\
                        .first()
        return person
    finally:
        session.close()


def increment_access_count(user_id):
    session = Session()
    try:
        person = session.query(Member).get(user_id)
        if person:
            person.access_count += 1
            person.last_seen = datetime.utcnow()
            session.commit()
            return person.id
        return None
    finally:
        session.close()


def log_access(member_id):
    session = Session()
    try:
        log = AccessLog(member_id=member_id, accessed_at=datetime.utcnow())
        session.add(log)
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
