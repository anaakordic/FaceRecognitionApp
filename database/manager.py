import sqlite3
import json
import numpy as np
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "faces.db")

def create_tables():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS persons (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        embedding TEXT NOT NULL
    )
    """)

    conn.commit()
    conn.close()


def add_person(name, embedding):
    """
    Sprema novu osobu u bazu — embedding je numpy array (512).
    """
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    embedding_list = embedding.tolist()
    embedding_json = json.dumps(embedding_list)

    c.execute("INSERT INTO persons (name, embedding) VALUES (?, ?)", (name, embedding_json))
    conn.commit()
    conn.close()
    print(f"[OK] Osoba '{name}' spremljena u bazu.")


def get_all_persons():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute("SELECT id, name, embedding FROM persons")
    rows = c.fetchall()

    persons = []
    for pid, name, emb_json in rows:
        emb = np.array(json.loads(emb_json))
        persons.append((pid, name, emb))

    conn.close()
    return persons
