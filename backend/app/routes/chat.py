from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import ChatMessage, ChatSession, ModelCallLog, UploadedFile, User
from app.routes.sessions import touch_session
from app.schemas import AgenticReservedRequest, ChatSendRequest, ChatSendResponse
from app.services.context_manager import ContextManager
from app.services.model_client import ModelClient
from app.services.rag_service import get_rag_service


router = APIRouter(tags=["chat"])


@router.post("/api/chat/send", response_model=ChatSendResponse)
async def send_chat(
    payload: ChatSendRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ChatSendResponse:
    session = db.get(ChatSession, payload.session_id)
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    files = []
    if payload.file_ids:
        files = db.scalars(
            select(UploadedFile).where(
                UploadedFile.id.in_(payload.file_ids),
                UploadedFile.user_id == current_user.id,
            )
        ).all()
        if len(files) != len(payload.file_ids):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Some files were not found")
    assets = [
        {"id": str(item.id), "url": item.public_url, "mime_type": item.mime_type, "original_name": item.original_name}
        for item in files
    ]
    user_message = ChatMessage(
        session_id=session.id,
        user_id=current_user.id,
        role="user",
        content=payload.text,
        assets=assets,
    )
    db.add(user_message)
    db.flush()

    context = ContextManager().build_context(
        db=db,
        session=session,
        current_user=current_user,
        current_text=payload.text,
        current_message_id=user_message.id,
    )
    model_client = ModelClient()
    recognition_result = await model_client.recognize(
        text=payload.text,
        image_paths=[item.storage_path for item in files],
        context=context,
    )
    if payload.response_mode == "rag":
        recognized = recognition_result["parsed"]
        rag_result = get_rag_service().search(
            text=payload.text,
            molecular_formula=recognized.get("molecular_formula"),
            smiles=recognized.get("smiles"),
            keywords=recognized.get("structure_keywords") or [],
            top_k=5,
        )
        merged_parsed = get_rag_service().build_answer(
            question=payload.text,
            recognition=recognized,
            rag_result=rag_result,
        )
        model_result = {
            **recognition_result,
            "text": merged_parsed.get("answer") or recognition_result.get("text") or "",
            "parsed": merged_parsed,
            "request_payload": {
                **(recognition_result.get("request_payload") or {}),
                "response_mode": payload.response_mode,
                "rag_query": rag_result["query"],
                "rag_index_name": rag_result["index_name"],
                "rag_hits": rag_result["hits"],
            },
        }
    else:
        model_result = {
            **recognition_result,
            "parsed": {
                **recognition_result["parsed"],
                "response_mode": payload.response_mode,
                "rag": {
                    "enabled": False,
                    "query": {},
                    "hits": [],
                    "retrieval_latency_ms": 0,
                    "index_name": "",
                    "embedding_model": "",
                    "reranker_model": None,
                    "fallback_used": False,
                },
            },
            "request_payload": {
                **(recognition_result.get("request_payload") or {}),
                "response_mode": payload.response_mode,
            },
        }
    assistant_message = ChatMessage(
        session_id=session.id,
        user_id=current_user.id,
        role="assistant",
        content=model_result["parsed"].get("answer") or model_result.get("text") or "",
        assets=[],
        model_name=model_result["model_name"],
        model_result=model_result["parsed"],
        token_usage=model_result["usage"],
        latency_ms=model_result["latency_ms"],
        error=model_result["error"],
    )
    db.add(assistant_message)
    db.flush()

    call_log = ModelCallLog(
        user_id=current_user.id,
        session_id=session.id,
        message_id=assistant_message.id,
        model_name=model_result["model_name"],
        request_payload=model_result["request_payload"],
        raw_response=model_result["raw_response"],
        parsed_response=model_result["parsed"],
        token_usage=model_result["usage"],
        latency_ms=model_result["latency_ms"],
        status="failed" if model_result["error"] else "success",
        error=model_result["error"],
    )
    db.add(call_log)
    touch_session(db, session, payload.text[:18] if payload.text else None)
    db.commit()
    db.refresh(user_message)
    db.refresh(assistant_message)
    return ChatSendResponse(user_message=user_message, assistant_message=assistant_message)


@router.post("/api/agentic/chat/send")
def reserved_agentic_chat(
    payload: AgenticReservedRequest,
    current_user: User = Depends(get_current_user),
) -> dict:
    return {
        "enabled": False,
        "mode": payload.mode,
        "message": "Agentic mode is reserved. Future flow: lightweight image parsing -> base LLM -> RDKit verification -> strong VLM fallback.",
        "user_id": str(current_user.id),
        "created_at": datetime.utcnow().isoformat(),
    }
