import json
import os
from datetime import datetime
from typing import Dict, List

from app.core.config import SESSIONS_FILE, DATA_DIR


class SessionManager:
    def __init__(self):
        os.makedirs(DATA_DIR, exist_ok=True)
        self.data = self._load()

    def _load(self) -> Dict:
        if os.path.exists(SESSIONS_FILE):
            try:
                with open(SESSIONS_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                pass
        return {}

    def _save(self):
        with open(SESSIONS_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, indent=2, ensure_ascii=False)

    def get_or_create_session(self, user_id: str, session_id: str) -> Dict:
        if user_id not in self.data:
            self.data[user_id] = {}
        if session_id not in self.data[user_id]:
            self.data[user_id][session_id] = {
                'created_at': datetime.utcnow().isoformat(),
                'chat_history': []
            }
            self._save()
        return self.data[user_id][session_id]

    def add_message(self, user_id: str, session_id: str, message: str, response: str):
        session = self.get_or_create_session(user_id, session_id)
        session['chat_history'].append({
            'message': message,
            'response': response,
            'timestamp': datetime.utcnow().isoformat()
        })
        self._save()

    def get_history(self, user_id: str, session_id: str) -> List[Dict]:
        session = self.get_or_create_session(user_id, session_id)
        return session.get('chat_history', [])

    def get_user_sessions(self, user_id: str) -> List[Dict]:
        if user_id not in self.data:
            return []
        return [
            {
                'session_id': sid,
                'created_at': data.get('created_at'),
                'message_count': len(data.get('chat_history', []))
            }
            for sid, data in self.data[user_id].items()
        ]

    def get_session_count(self, user_id: str) -> int:
        if user_id not in self.data:
            return 0
        return len(self.data[user_id])


session_manager = SessionManager()
