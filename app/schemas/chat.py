from pydantic import BaseModel


class ChatRequest(BaseModel):
    user_id: str
    session_id: str
    message: str


class ChatResponse(BaseModel):
    user_id: str
    session_id: str
    response: str


class DocumentUploadResponse(BaseModel):
    id: str
    user_id: str
    session_id: str
    title: str
    message: str


class DocumentPreview(BaseModel):
    id: str
    title: str
    preview: str


class DocumentListResponse(BaseModel):
    documents: list[DocumentPreview]


class SessionInfo(BaseModel):
    session_id: str
    created_at: str
    message_count: int


class UserSessionsResponse(BaseModel):
    user_id: str
    session_count: int
    sessions: list[SessionInfo]
