from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

Base = declarative_base()
engine = create_engine("sqlite:///employees.db", echo=False)
Session = sessionmaker(bind=engine)

def init_db():
    from database.models import Employee
    Base.metadata.create_all(engine)

def save_person(name, embedding):
    from database.models import Employee
    session = Session()
    try:
        emp = Employee(
            name=name,
            embedding=embedding.tobytes()
        )
        session.add(emp)
        session.commit()
        print(f"[DB] Osoba '{name}' spremljena.")
    except Exception as e:
        session.rollback()
        print(f"[DB ERROR] {e}")
        raise e
    finally:
        session.close()


def get_all_people():
    from database.models import Employee
    session = Session()
    people = session.query(Employee).all()
    session.close()
    return people
