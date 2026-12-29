import logging
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from .agent import AgentService
from .config import Settings, get_settings
from .db import get_db, init_db
from .logging_config import configure_logging
from .model_clients import make_llm
from .models import ChatSession, Message, SourceChunk
from .schemas import ChatRequest, ChatResponse, HealthOut, SessionCreate, SessionOut

settings = get_settings()
configure_logging(settings.log_level)
log = logging.getLogger("lenny-assistant")


@asynccontextmanager
async def lifespan(_: FastAPI):
    try:
        init_db()
        log.info("startup_complete provider=%s", settings.llm_provider)
    except SQLAlchemyError as exc:
        log.error("database_startup_failed error=%s", exc)
    yield


app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def agent(db: Session = Depends(get_db), cfg: Settings = Depends(get_settings)) -> AgentService:
    return AgentService(db, make_llm(cfg), cfg)


@app.get("/health", response_model=HealthOut)
def health(db: Session = Depends(get_db), cfg: Settings = Depends(get_settings)) -> HealthOut:
    warnings: list[str] = []
    database = "ok"
    chunks = 0
    try:
        chunks = db.query(SourceChunk).count()
    except Exception as exc:
        database = "error"
        warnings.append(str(exc))
    model = cfg.ollama_model if cfg.llm_provider == "ollama" else cfg.openai_model if cfg.llm_provider == "openai" else cfg.anthropic_model
    if cfg.llm_provider == "openai" and not cfg.openai_api_key:
        warnings.append("OPENAI_API_KEY missing")
    if cfg.llm_provider == "anthropic" and not cfg.anthropic_api_key:
        warnings.append("ANTHROPIC_API_KEY missing")
    return HealthOut(ok=database == "ok", database=database, provider=cfg.llm_provider, model=model, indexed_chunks=chunks, warnings=warnings)


@app.post("/sessions", response_model=SessionOut)
def create_session(payload: SessionCreate, svc: AgentService = Depends(agent)) -> SessionOut:
    session = svc.create_session(payload.user_id, payload.title)
    return SessionOut(id=session.id, user_id=session.user_id, title=session.title, provider=session.provider, created_at=session.created_at)


@app.get("/sessions", response_model=list[SessionOut])
def list_sessions(user_id: str = "demo-user", db: Session = Depends(get_db)) -> list[SessionOut]:
    sessions = db.scalars(select(ChatSession).where(ChatSession.user_id == user_id).order_by(ChatSession.updated_at.desc())).all()
    return [SessionOut(id=s.id, user_id=s.user_id, title=s.title, provider=s.provider, created_at=s.created_at) for s in sessions]


@app.get("/sessions/{session_id}/messages")
def get_messages(session_id: str, db: Session = Depends(get_db)):
    session = db.get(ChatSession, session_id)
    if not session:
        raise HTTPException(status_code=404, detail={"code": "session_not_found", "message": "Session does not exist."})
    rows = db.scalars(select(Message).where(Message.session_id == session_id).order_by(Message.id)).all()
    return [{"role": m.role, "content": m.content, "metadata": m.message_metadata, "created_at": m.created_at} for m in rows]


@app.post("/chat/{session_id}", response_model=ChatResponse)
async def chat_existing(session_id: str, payload: ChatRequest, svc: AgentService = Depends(agent)) -> ChatResponse:
    session, answer, citations, artifact = await svc.run(session_id, payload.user_id, payload.message, payload.mode)
    return ChatResponse(session_id=session.id, answer=answer, provider=svc.llm.provider, citations=citations, artifact=artifact)


@app.post("/chat", response_model=ChatResponse)
async def chat_new(payload: ChatRequest, svc: AgentService = Depends(agent)) -> ChatResponse:
    session, answer, citations, artifact = await svc.run(None, payload.user_id, payload.message, payload.mode)
    return ChatResponse(session_id=session.id, answer=answer, provider=svc.llm.provider, citations=citations, artifact=artifact)
