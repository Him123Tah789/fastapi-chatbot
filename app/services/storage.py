import json
import os
import uuid
from datetime import datetime
from typing import Dict, List

from app.core.config import DOCUMENTS_FILE, DATA_DIR


def load_documents() -> List[Dict]:
    os.makedirs(DATA_DIR, exist_ok=True)
    if not os.path.exists(DOCUMENTS_FILE):
        return []
    with open(DOCUMENTS_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_documents(documents: List[Dict]):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(DOCUMENTS_FILE, 'w', encoding='utf-8') as f:
        json.dump(documents, f, indent=2, ensure_ascii=False)


def save_document(user_id: str, session_id: str, title: str, content: str) -> Dict:
    documents = load_documents()
    document = {
        'id': str(uuid.uuid4())[:8],
        'user_id': user_id,
        'session_id': session_id,
        'title': title,
        'content': content,
        'created_at': datetime.now().isoformat()
    }
    documents.append(document)
    save_documents(documents)
    return document


def get_session_documents(user_id: str, session_id: str) -> List[Dict]:
    documents = load_documents()
    return [d for d in documents if d.get('user_id') == user_id and d.get('session_id') == session_id]


def get_all_documents() -> List[Dict]:
    return load_documents()


def delete_document(user_id: str, session_id: str, doc_id: str) -> bool:
    documents = load_documents()
    updated = [d for d in documents if not (d['id'] == doc_id and d.get('user_id') == user_id and d.get('session_id') == session_id)]
    if len(updated) == len(documents):
        return False
    save_documents(updated)
    return True
