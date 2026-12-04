from datetime import date, datetime
from uuid import uuid4
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import ValidationError
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.db.session import get_db
from app.models import Chunk, Document, InterviewBooking
from app.schemas.chat import ChatRequest, ChatResponse, BookingDetails
from app.services.chunking import chunk_text
from app.services.document_loader import extract_text
from app.services.llm import LLMService
from app.services.rag import RAGService
from app.services.vector_store import VectorStore

router = APIRouter()
_ALLOWED = {".pdf", ".txt"}

@router.post("/documents/ingest", status_code=201, tags=["documents"])
async def ingest_document(
    file: UploadFile = File(...),
    strategy: str = Form("recursive"),
    db: Session = Depends(get_db),
) -> dict:
    settings = get_settings()
    if strategy not in {"fixed", "recursive"}:
        raise HTTPException(status_code=400, detail="strategy must be 'fixed' or 'recursive'.")
    suffix = ("." + file.filename.rsplit(".", 1)[-1].lower()) if file.filename and "." in file.filename else ""
    if suffix not in _ALLOWED:
        raise HTTPException(status_code=415, detail="Only .pdf and .txt files are supported.")
    content = await file.read(settings.max_upload_bytes + 1)
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail=f"File exceeds {settings.max_upload_mb} MB limit.")
    try:
        extracted = extract_text(file.filename or "upload", content)
        chunks = chunk_text(extracted, strategy, settings.chunk_size, settings.chunk_overlap)
        if not chunks:
            raise ValueError("Document produced no chunks.")
        llm = LLMService()
        vectors = llm.embed(chunks)
        document_id = str(uuid4())
        chunk_ids = [str(uuid4()) for _ in chunks]
        vector_store = VectorStore()
        vector_store.upsert(
            chunk_ids, vectors,
            [{"document_id": document_id, "filename": file.filename or "upload", "text": chunk, "ordinal": i}
             for i, chunk in enumerate(chunks)]
        )
        document = Document(id=document_id, filename=file.filename or "upload",
                            content_type=file.content_type or "application/octet-stream",
                            strategy=strategy, total_chunks=len(chunks))
        db.add(document)
        db.add_all([Chunk(id=chunk_ids[i], document_id=document_id, ordinal=i, text=chunk)
                    for i, chunk in enumerate(chunks)])
        db.commit()
        return {"document_id": document_id, "filename": document.filename,
                "strategy": strategy, "chunks_created": len(chunks), "status": "indexed"}
    except (ValueError, RuntimeError) as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=502, detail=f"Ingestion failed: {type(exc).__name__}") from exc

@router.post("/chat", response_model=ChatResponse, tags=["chat"])
def chat(payload: ChatRequest, db: Session = Depends(get_db)) -> ChatResponse:
    try:
        rag = RAGService()
        answer, history = rag.respond(payload.session_id, payload.message)
        # Extract booking details from the current multi-turn conversation.
        conversation = "\n".join(f"{m['role']}: {m['content']}" for m in history[-12:])
        raw = rag.llm.extract_booking(conversation)
        booking = BookingDetails.model_validate(raw)
        if not booking.booking_intent:
            return ChatResponse(session_id=payload.session_id, answer=answer)
        existing = db.query(InterviewBooking).filter(InterviewBooking.session_id == payload.session_id).first()
        if existing:
            return ChatResponse(session_id=payload.session_id,
                                answer=f"An interview booking request is already saved for {existing.interview_date} at {existing.interview_time}.",
                                booking_status="already_booked", booking_id=existing.id)
        required = {
            "candidate_name": booking.candidate_name,
            "email": str(booking.email) if booking.email else None,
            "interview_date": booking.interview_date,
            "interview_time": booking.interview_time,
        }
        missing = [key for key, value in required.items() if not value]
        if missing:
            friendly = {
                "candidate_name": "your full name", "email": "your email address",
                "interview_date": "the interview date (YYYY-MM-DD)",
                "interview_time": "the interview time (HH:MM, 24-hour)",
            }
            follow_up = "To arrange the interview, please provide " + ", ".join(friendly[k] for k in missing) + "."
            return ChatResponse(session_id=payload.session_id, answer=follow_up, booking_status="needs_details")
        try:
            date.fromisoformat(required["interview_date"])
            datetime.strptime(required["interview_time"], "%H:%M")
        except ValueError:
            return ChatResponse(session_id=payload.session_id,
                                answer="Please provide a valid date (YYYY-MM-DD) and time (HH:MM, 24-hour).",
                                booking_status="needs_correction")
        booking_id = str(uuid4())
        db.add(InterviewBooking(
            id=booking_id, session_id=payload.session_id,
            candidate_name=required["candidate_name"], email=required["email"],
            interview_date=required["interview_date"], interview_time=required["interview_time"],
        ))
        db.commit()
        return ChatResponse(session_id=payload.session_id,
                            answer=f"Your interview booking request has been saved for {required['interview_date']} at {required['interview_time']}.",
                            booking_status="booked", booking_id=booking_id)
    except (RuntimeError, ValidationError) as exc:
        raise HTTPException(status_code=503, detail=f"Chat service unavailable or invalid extraction: {type(exc).__name__}") from exc
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=502, detail=f"Chat request failed: {type(exc).__name__}") from exc
