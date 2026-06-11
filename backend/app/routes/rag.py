from fastapi import APIRouter, Depends, Query

from app.auth import get_current_user
from app.models import User
from app.schemas import RagIngestResponse, RagSearchRequest, RagSearchResponse
from app.services.rag_service import get_rag_service


router = APIRouter(prefix="/api/rag", tags=["rag"])


@router.post("/ingest/benchmark", response_model=RagIngestResponse)
def ingest_benchmark(
    force: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
) -> RagIngestResponse:
    del current_user
    return RagIngestResponse(**get_rag_service().ingest_benchmark(force=force))


@router.post("/search", response_model=RagSearchResponse)
def search_rag(
    payload: RagSearchRequest,
    current_user: User = Depends(get_current_user),
) -> RagSearchResponse:
    del current_user
    result = get_rag_service().search(
        text=payload.text,
        molecular_formula=payload.molecular_formula,
        smiles=payload.smiles,
        keywords=payload.keywords,
        top_k=payload.top_k,
    )
    return RagSearchResponse(**result)
