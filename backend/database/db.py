
import sqlite3
from pathlib import Path

DATABASE_PATH = Path("storage/studymate.db")


def get_connection():
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    return connection


def initialize_database():

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS documents (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                filename TEXT NOT NULL,

                file_hash TEXT NOT NULL UNIQUE,

                file_path TEXT NOT NULL,

                file_size INTEGER NOT NULL,

                status TEXT NOT NULL DEFAULT 'uploaded',

                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

            )
        """)
    
        connection.execute("""
            CREATE TABLE IF NOT EXISTS document_pages (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                document_id INTEGER NOT NULL,

                page_number INTEGER NOT NULL,

                page_text TEXT NOT NULL,

                FOREIGN KEY (document_id)
                    REFERENCES documents(id),

                UNIQUE(document_id, page_number)

            )
        """)



        connection.execute("""
            CREATE TABLE IF NOT EXISTS chat_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL DEFAULT 'New chat',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS chat_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                sources_json TEXT NOT NULL DEFAULT '[]',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES chat_sessions(id)
                    ON DELETE CASCADE
            )
        """)

        connection.commit()
