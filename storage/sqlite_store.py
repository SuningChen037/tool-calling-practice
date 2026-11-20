import sqlite3
from contextlib import closing

class SQLiteStore:
    def __init__(self, db_path="agent.db"):
        self.db_path = db_path
        self.init_db()

    def connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def init_db(self):
        with closing(self.connect()) as conn:
            with conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS sessions (
                        session_id TEXT PRIMARY KEY,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                conn.execute("""
                    CREATE TABLE IF NOT EXISTS messages (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        session_id TEXT NOT NULL,
                        role TEXT NOT NULL,
                        content TEXT NOT NULL,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (session_id)
                            REFERENCES sessions(session_id)
                    )
                """)

                conn.execute("""
                    CREATE TABLE IF NOT EXISTS requests (
                        request_id TEXT PRIMARY KEY,
                        session_id TEXT NOT NULL,
                        message TEXT NOT NULL,
                        status TEXT NOT NULL,
                        response TEXT,
                        FOREIGN KEY (session_id)
                            REFERENCES sessions(session_id)
                    )
                """)

    
    def claim_request(self, request_id, session_id, message):
        with closing(self.connect()) as conn:
            with conn:
                cursor = conn.execute(
                    """
                    INSERT OR IGNORE INTO requests
                        (request_id, session_id, message, status)
                    VALUES (?, ?, ?, 'processing')
                    """,
                    (request_id, session_id, message)
                )

                return cursor.rowcount == 1
    
    def get_request(self, request_id):
        with closing(self.connect()) as conn:
            row = conn.execute(
                """
                SELECT session_id, message, status, response
                FROM requests
                WHERE request_id = ?
                """,
                (request_id,)
            ).fetchone()

        if row is None:
            return None

        return {
            "session_id": row[0],
            "message": row[1],
            "status": row[2],
            "response": row[3]
        }

        
    def create_session(self, session_id: str):
        with closing(self.connect()) as conn:
            with conn:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO sessions (session_id)
                    VALUES (?)
                    """,
                    (session_id,)
                )
        
    def save_message(self, session_id, role, content):
        with closing(self.connect()) as conn:
            with conn:
                conn.execute(
                    """
                    INSERT INTO messages (session_id, role, content)
                    VALUES (?, ?, ?)
                    """,
                    (session_id, role, content)
                )

                conn.execute(
                    """
                    UPDATE sessions
                    SET updated_at = CURRENT_TIMESTAMP
                    WHERE session_id = ?
                    """,
                    (session_id,)
                )
    
    def get_messages(self, session_id: str):
        with closing(self.connect()) as conn:
            with conn:
                cursor = conn.execute(
                    """
                    SELECT role, content
                    FROM messages
                    WHERE session_id = ?
                    ORDER BY id ASC
                    """,
                    (session_id,)
                )

                rows = cursor.fetchall()

        return [
            {"role": role, "content": content}
            for role, content in rows
        ]
    
    def save_exchange(
            self,
            session_id,
            user_message,
            assistant_message,
            request_id
        ):
            with closing(self.connect()) as conn:
                with conn:
                    conn.execute(
                        """
                        INSERT INTO messages (session_id, role, content)
                        VALUES (?, 'user', ?)
                        """,
                        (session_id, user_message)
                    )

                    conn.execute(
                        """
                        INSERT INTO messages (session_id, role, content)
                        VALUES (?, 'assistant', ?)
                        """,
                        (session_id, assistant_message)
                    )

                    conn.execute(
                        """
                        UPDATE sessions
                        SET updated_at = CURRENT_TIMESTAMP
                        WHERE session_id = ?
                        """,
                        (session_id,)
                    )

                    cursor = conn.execute(
                        """
                        UPDATE requests
                        SET status = 'completed', response = ?
                        WHERE request_id = ?
                        AND session_id = ?
                        AND status = 'processing'
                        """,
                        (assistant_message, request_id, session_id)
                    )

                    if cursor.rowcount != 1:
                        raise RuntimeError("Request completion conflict")