from pathlib import Path

from langchain.schema import Document

from app.services.file_filter import should_include_file, should_skip_dir


def iter_code_files(project_dir: Path):
    for path in project_dir.rglob("*"):
        if path.is_dir() and should_skip_dir(path.name):
            continue
        if path.is_file():
            include, reason = should_include_file(path)
            if include:
                yield path, "ok"
            else:
                yield path, reason


def load_documents(project_dir: Path) -> tuple[list[Document], list[dict]]:
    docs: list[Document] = []
    skipped: list[dict] = []

    for path, status in iter_code_files(project_dir):
        if status != "ok":
            skipped.append({"path": str(path), "reason": status})
            continue

        try:
            content = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            skipped.append({"path": str(path), "reason": "read_error"})
            continue

        rel_path = str(path.relative_to(project_dir))
        docs.append(Document(page_content=content, metadata={"source": rel_path}))

    return docs, skipped
