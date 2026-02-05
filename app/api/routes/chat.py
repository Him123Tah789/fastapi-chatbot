from fastapi import APIRouter, HTTPException, UploadFile, File, Form

from app.schemas.chat import ChatRequest, ChatResponse
from app.services.session import session_manager
from app.services.storage import save_document, get_session_documents
from app.services.rag import rag_service

router = APIRouter()


# ===== Chat Endpoints =====

@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Chat with the bot. Auto-creates user and session if not exist."""
    response = rag_service.generate_response(request.user_id, request.session_id, request.message)
    session_manager.add_message(request.user_id, request.session_id, request.message, response)
    return ChatResponse(user_id=request.user_id, session_id=request.session_id, response=response)


@router.get("/user/{user_id}/sessions")
async def get_user_sessions(user_id: str):
    """Get all sessions for a user with session count."""
    sessions = session_manager.get_user_sessions(user_id)
    return {
        "user_id": user_id,
        "session_count": len(sessions),
        "sessions": sessions
    }


# ===== Document Endpoints =====

def extract_text_from_pdf(content: bytes) -> str:
    try:
        import PyPDF2
        import io
        reader = PyPDF2.PdfReader(io.BytesIO(content))
        return '\n'.join(page.extract_text() or '' for page in reader.pages)
    except ImportError:
        raise HTTPException(status_code=500, detail="PyPDF2 not installed")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error reading PDF: {e}")


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    user_id: str = Form(...),
    session_id: str = Form(...),
    title: str = Form(None)
):
    """Upload a document to a specific user session."""
    content = await file.read()
    filename = (file.filename or "").lower()

    if filename.endswith('.pdf'):
        text = extract_text_from_pdf(content)
        if not text.strip():
            raise HTTPException(status_code=400, detail="Could not extract text from PDF")
    else:
        try:
            text = content.decode('utf-8')
        except:
            try:
                text = content.decode('latin-1')
            except:
                raise HTTPException(status_code=400, detail="Unable to read file")

    doc = save_document(user_id, session_id, title or file.filename, text)
    return {"id": doc['id'], "user_id": user_id, "session_id": session_id, "title": doc['title'], "message": "Document uploaded"}


@router.get("/user/{user_id}/session/{session_id}/documents")
async def list_session_documents(user_id: str, session_id: str):
    """List documents for a specific user session."""
    docs = get_session_documents(user_id, session_id)
    return {"documents": [
        {"id": d['id'], "title": d['title'], "preview": d['content'][:150] + '...' if len(d['content']) > 150 else d['content']}
        for d in docs
    ]}
