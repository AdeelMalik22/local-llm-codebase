import shutil
import time
import zipfile
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

from app.config import UPLOADS_DIR, VECTORSTORE_DIR
from app.services.code_loader import load_documents
from app.services.embedding_service import create_and_save_index, split_documents
from app.services.rag_service import ask_project

router = APIRouter(tags=["chat"])


class ChatRequest(BaseModel):
    project_id: str = Field(min_length=1)
    question: str = Field(min_length=1)
    top_k: int = Field(default=4, ge=1, le=10)


def _safe_extract_zip(zip_path: Path, target_dir: Path) -> None:
    target_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zip_ref:
        for member in zip_ref.infolist():
            member_path = target_dir / member.filename
            resolved = member_path.resolve()
            if not str(resolved).startswith(str(target_dir.resolve())):
                raise HTTPException(status_code=400, detail="Unsafe ZIP path detected")
        zip_ref.extractall(target_dir)


@router.post("/upload-code")
async def upload_code(file: UploadFile = File(...), project_id: str = Form("default_project")):
    if not file.filename or not file.filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="Please upload a .zip file")

    start = time.perf_counter()
    project_upload_dir = UPLOADS_DIR / project_id
    project_index_dir = VECTORSTORE_DIR / project_id

    if project_upload_dir.exists():
        shutil.rmtree(project_upload_dir)
    if project_index_dir.exists():
        shutil.rmtree(project_index_dir)

    project_upload_dir.mkdir(parents=True, exist_ok=True)
    zip_path = project_upload_dir / "source.zip"

    content = await file.read()
    zip_path.write_bytes(content)

    try:
        _safe_extract_zip(zip_path, project_upload_dir)
    except zipfile.BadZipFile as exc:
        raise HTTPException(status_code=400, detail="Invalid ZIP file") from exc

    docs, skipped = load_documents(project_upload_dir)
    if not docs:
        raise HTTPException(status_code=400, detail="No supported code files found in ZIP")

    chunks = split_documents(docs)
    create_and_save_index(chunks, project_index_dir)

    duration_ms = int((time.perf_counter() - start) * 1000)
    return {
        "project_id": project_id,
        "files_indexed": len(docs),
        "chunks_created": len(chunks),
        "skipped_files": skipped,
        "vectorstore_path": str(project_index_dir),
        "duration_ms": duration_ms,
    }


@router.post("/chat")
def chat(request: ChatRequest):
    try:
        response = ask_project(request.project_id, request.question, top_k=request.top_k)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Chat failed: {exc}") from exc

    return {
        "project_id": request.project_id,
        "answer": response["answer"],
        "sources": response["sources"],
    }

