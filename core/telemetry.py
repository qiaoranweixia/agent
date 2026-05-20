# generic_agent_v2/core/telemetry.py
# (Please paste the code here)
# generic_agent_v2/core/telemetry.py
import sqlite3
import os
import json
from datetime import datetime

class AgentTracker:
    def __init__(self, db_path="./workspace/agent_traces.db"):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.db_path = db_path
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS traces (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT, timestamp DATETIME, turn INTEGER,
                    event_type TEXT, tool_name TEXT, content TEXT
                )
            """)

    def log_event(self, session_id: str, turn: int, event_type: str, tool_name: str = "", content: str = ""):
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("INSERT INTO traces (session_id, timestamp, turn, event_type, tool_name, content) VALUES (?, ?, ?, ?, ?, ?)",
                             (session_id, datetime.now(), turn, event_type, tool_name, content))
        except Exception: pass