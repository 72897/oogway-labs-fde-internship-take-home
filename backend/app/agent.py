import re
import uuid
from sqlalchemy import select
from sqlalchemy.orm import Session
from .config import Settings
from .model_clients import LLMClient, LLMUnavailable
from .models import ChatSession, Message
from .retrieval import RetrievedChunk, retrieve
from .schemas import Artifact, Citation


BASE_SYSTEM = """You are The Lenny Growth Assistant, an internal product and growth research assistant.
Answer only from the supplied Lenny Podcast transcript excerpts. Cite episode/source names inline.
If the excerpts do not support an answer, say so and suggest what source would be needed.
Keep the answer useful, concrete, and honest."""

SHIP30_SYSTEM = """You are using a dedicated Ship 30 for 30 content skill.
Principles encoded for the skill: start with a sharp promise or tension, use one idea per section,
make the post skimmable, use short paragraphs, show the reader a useful transformation, and end
with a concrete takeaway. Keep claims grounded in the supplied transcript excerpts."""

ARTIFACT_SYSTEM = """Create a single artifact grounded in the transcript context and conversation.
For markdown, return only markdown. For html, return a complete self-contained HTML/CSS snippet.
Do not include script tags, event handlers, external network requests, forms, iframes, or tracking."""


class AgentService:
    def __init__(self, db: Session, llm: LLMClient, settings: Settings):
        self.db = db
        self.llm = llm
        self.settings = settings

    def create_session(self, user_id: str, title: str) -> ChatSession:
        session = ChatSession(id=uuid.uuid4().hex, user_id=user_id, title=title, provider=self.llm.provider)
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    def get_or_create_session(self, session_id: str | None, user_id: str) -> ChatSession:
        if session_id:
            session = self.db.get(ChatSession, session_id)
            if session:
                return session
        return self.create_session(user_id=user_id, title="New chat")

    def history(self, session_id: str, limit: int = 8) -> list[Message]:
        stmt = select(Message).where(Message.session_id == session_id).order_by(Message.id.desc()).limit(limit)
        return list(reversed(self.db.scalars(stmt).all()))

    async def run(self, session_id: str | None, user_id: str, message: str, mode: str) -> tuple[ChatSession, str, list[Citation], Artifact | None]:
        session = self.get_or_create_session(session_id, user_id)
        chunks = retrieve(self.db, message, limit=self.settings.max_context_chunks)
        citations = [self._citation(c) for c in chunks]
        self.db.add(Message(session_id=session.id, role="user", content=message, message_metadata={"mode": mode}))

        if not chunks:
            answer = "I could not find enough support in the indexed Lenny transcripts to answer that. Try ingesting more episodes or ask about product, growth, retention, pricing, research, or leadership topics covered by the corpus."
            artifact = None
        else:
            context = self._format_context(chunks)
            artifact = None
            if mode == "ship30":
                prompt = f"Write an approximately 1,250 word Ship 30 for 30 style essay for this request:\n{message}\n\nTranscript context:\n{context}"
                answer = await self._complete_with_fallback(SHIP30_SYSTEM, prompt)
            elif mode in {"artifact_markdown", "artifact_html"}:
                kind = "markdown" if mode == "artifact_markdown" else "html"
                prompt = f"Generate a {kind} artifact for this request:\n{message}\n\nTranscript context:\n{context}"
                content = await self._complete_with_fallback(ARTIFACT_SYSTEM, prompt)
                if kind == "html":
                    content = self._strip_unsafe_html(content)
                artifact = Artifact(type=kind, title=self._artifact_title(message), content=content[: self.settings.artifact_max_chars])
                answer = f"I created a {kind.upper()} artifact grounded in the retrieved Lenny transcript excerpts. Review it in the artifact viewer."
            else:
                history = "\n".join(f"{m.role}: {m.content[:800]}" for m in self.history(session.id))
                prompt = f"Conversation so far:\n{history}\n\nUser question:\n{message}\n\nTranscript context:\n{context}"
                answer = await self._complete_with_fallback(BASE_SYSTEM, prompt)

        self.db.add(Message(session_id=session.id, role="assistant", content=answer, message_metadata={"citations": [c.model_dump() for c in citations], "artifact": artifact.model_dump() if artifact else None}))
        self.db.commit()
        return session, answer, citations, artifact

    async def _complete_with_fallback(self, system: str, prompt: str) -> str:
        try:
            return await self.llm.complete(system, [{"role": "user", "content": prompt}])
        except LLMUnavailable as exc:
            return f"Model call failed gracefully: {exc}\n\nThe retrieved sources are available, but generation could not complete. Check provider settings or Ollama availability."

    def _format_context(self, chunks: list[RetrievedChunk]) -> str:
        parts = []
        for i, chunk in enumerate(chunks, start=1):
            parts.append(f"[{i}] {chunk.title} | guest={chunk.guest or 'unknown'} | source={chunk.source_id} | chunk={chunk.chunk_index}\n{chunk.content[:2200]}")
        return "\n\n".join(parts)

    def _citation(self, chunk: RetrievedChunk) -> Citation:
        return Citation(
            title=chunk.title,
            guest=chunk.guest,
            source_id=chunk.source_id,
            chunk_index=chunk.chunk_index,
            url=chunk.url,
            excerpt=chunk.content[:320],
            score=round(chunk.score, 3),
        )

    def _artifact_title(self, message: str) -> str:
        clean = re.sub(r"\s+", " ", message).strip()
        return clean[:72] or "Generated artifact"

    def _strip_unsafe_html(self, html: str) -> str:
        html = re.sub(r"<\s*script[^>]*>.*?<\s*/\s*script\s*>", "", html, flags=re.I | re.S)
        html = re.sub(r"\son\w+\s*=\s*(['\"]).*?\1", "", html, flags=re.I | re.S)
        html = re.sub(r"\s(src|href)\s*=\s*(['\"])\s*(javascript:|data:)[^'\"]*\2", "", html, flags=re.I)
        html = re.sub(r"<\s*(iframe|object|embed|form|input|button)[^>]*>.*?<\s*/\s*\1\s*>", "", html, flags=re.I | re.S)
        return html
