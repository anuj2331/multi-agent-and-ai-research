from asyncio import to_thread
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from pypdf.errors import PdfReadError

from app.auth import require_user
from app.ingestion.loaders import load_document
from app.ingestion.pipeline import delete_document, ingest_text, list_documents
from app.schemas.requests import AddTextRequest
from app.schemas.responses import AddDocumentResponse, DocumentSummary

router = APIRouter(dependencies=[Depends(require_user)])


@router.get("/documents", response_model=list[DocumentSummary])
async def get_documents(request: Request) -> list[DocumentSummary]:
    documents = await to_thread(
        list_documents,
        request.app.state.vector_store,
        request.app.state.settings,
    )
    return [DocumentSummary(**document) for document in documents]


@router.post("/documents", response_model=AddDocumentResponse)
async def add_document(payload: AddTextRequest, request: Request) -> AddDocumentResponse:
    document_id, chunks_added = await to_thread(
        ingest_text,
        request.app.state.vector_store,
        payload.text,
        payload.source,
        request.app.state.settings,
    )
    if chunks_added == 0:
        raise HTTPException(status_code=422, detail="No text chunks were produced from the document.")
    return AddDocumentResponse(
        document_id=document_id,
        source=payload.source,
        chunks_added=chunks_added,
    )


@router.post("/documents/upload", response_model=AddDocumentResponse)
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    source: str | None = Form(default=None),
) -> AddDocumentResponse:
    settings = request.app.state.settings
    content = await file.read(settings.max_upload_bytes + 1)
    await file.close()
    if len(content) > settings.max_upload_bytes:
        limit_mb = settings.max_upload_bytes / 1_000_000
        raise HTTPException(status_code=413, detail=f"The uploaded file exceeds the {limit_mb:g} MB limit.")

    filename = Path(file.filename or "upload.txt").name
    try:
        text = await to_thread(load_document, filename, content)
    except (UnicodeDecodeError, PdfReadError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    document_source = (source or filename).strip()
    if not document_source:
        document_source = filename
    document_id, chunks_added = await to_thread(
        ingest_text,
        request.app.state.vector_store,
        text,
        document_source,
        settings,
    )
    if chunks_added == 0:
        raise HTTPException(status_code=422, detail="No text chunks were produced from the document.")
    return AddDocumentResponse(
        document_id=document_id,
        source=document_source,
        chunks_added=chunks_added,
    )


@router.delete("/documents/{document_id}", status_code=204)
async def remove_document(document_id: str, request: Request) -> None:
    removed = await to_thread(
        delete_document,
        request.app.state.vector_store,
        document_id,
        request.app.state.settings,
    )
    if not removed:
        raise HTTPException(status_code=404, detail="Document was not found.")
