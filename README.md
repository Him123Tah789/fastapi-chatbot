# FastAPI RAG Chatbot

A FastAPI-based chatbot with RAG (Retrieval-Augmented Generation) and session management.

## Project Structure

```
fastapi-chatbot/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application entry point
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes/
│   │       ├── __init__.py
│   │       └── chat.py         # API endpoints
│   ├── core/
│   │   ├── __init__.py
│   │   └── config.py           # Configuration settings
│   ├── data/
│   │   └── __init__.py
│   ├── model/
│   │   └── __init__.py
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── chat.py             # Pydantic models
│   ├── services/
│   │   ├── __init__.py
│   │   ├── rag.py              # RAG service
│   │   ├── session.py          # Session management
│   │   └── storage.py          # Document storage
│   └── utils/
│       └── __init__.py
├── data/                        # JSON data storage
│   ├── documents.json
│   └── sessions.json
├── .env                         # Environment variables
├── .gitignore
├── README.md
└── requirements.txt
```

## Installation

```bash
pip install -r requirements.txt
```

## Running the Server

```bash
# From project root
python -m uvicorn app.main:app --reload

# Or run directly
python app/main.py
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/chat` | Chat with the bot |
| POST | `/upload` | Upload a document |
| GET | `/user/{user_id}/sessions` | Get user's sessions |
| GET | `/user/{user_id}/session/{session_id}/documents` | List session documents |

## Usage

### Chat
```bash
curl -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"user_id": "user1", "session_id": "session1", "message": "Hello"}'
```

### Upload Document
```bash
curl -X POST http://127.0.0.1:8000/upload \
  -F "file=@document.txt" \
  -F "user_id=user1" \
  -F "session_id=session1" \
  -F "title=My Document"
```

## Features

- **Session Management**: Isolated sessions per user
- **Document Upload**: Support for TXT and PDF files
- **RAG Search**: TF-IDF based document search
- **Dynamic Responses**: Conversational responses without documents
