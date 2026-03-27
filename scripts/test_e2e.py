import json
import sys
import tempfile
import zipfile
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient

from app.main import app


def fail(msg: str, payload=None, code: int = 1) -> None:
    print(f"[FAIL] {msg}")
    if payload is not None:
        try:
            print(json.dumps(payload, indent=2, ensure_ascii=True))
        except Exception:
            print(payload)
    sys.exit(code)


def ok(msg: str) -> None:
    print(f"[OK] {msg}")


def build_demo_zip(repo_root: Path) -> Path:
    demo_file = repo_root / "demo_project.py"
    if not demo_file.exists():
        demo_file.write_text(
            'def add(a: int, b: int) -> int:\n'
            '    return a + b\n',
            encoding="utf-8",
        )

    temp_dir = Path(tempfile.mkdtemp(prefix="cb_e2e_"))
    zip_path = temp_dir / "demo_project.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(demo_file, arcname="demo_project.py")
    return zip_path


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    client = TestClient(app)

    # 1) Health
    health = client.get("/health")
    if health.status_code != 200:
        fail("Health endpoint failed", {"status": health.status_code, "body": health.text})
    ok("Health endpoint is up")

    # 2) Upload
    zip_path = build_demo_zip(repo_root)
    with open(zip_path, "rb") as f:
        upload = client.post(
            "/upload-code",
            data={"project_id": "demo_test"},
            files={"file": ("demo_project.zip", f, "application/zip")},
        )

    if upload.status_code != 200:
        fail("Upload/index failed", {"status": upload.status_code, "body": upload.text})

    upload_json = upload.json()
    if upload_json.get("files_indexed", 0) < 1:
        fail("Upload returned no indexed files", upload_json)
    ok("Upload/index completed")

    # 3) Chat
    chat = client.post(
        "/chat",
        json={
            "project_id": "demo_test",
            "question": "What does the add function do?",
            "top_k": 4,
        },
    )
    if chat.status_code != 200:
        fail("Chat request failed", {"status": chat.status_code, "body": chat.text})

    chat_json = chat.json()
    answer = str(chat_json.get("answer", "")).strip()
    sources = chat_json.get("sources", [])

    if not answer:
        fail("Chat answer is empty", chat_json)
    if not isinstance(sources, list) or len(sources) == 0:
        fail("Chat returned no sources", chat_json)

    ok("Chat completed with answer + sources")
    print("\nE2E PASSED")
    print(json.dumps(
        {
            "health": {"status": 200},
            "upload": {
                "project_id": upload_json.get("project_id"),
                "files_indexed": upload_json.get("files_indexed"),
                "chunks_created": upload_json.get("chunks_created"),
            },
            "chat": {
                "project_id": chat_json.get("project_id"),
                "answer_preview": answer[:120],
                "sources_count": len(sources),
            },
        },
        indent=2,
        ensure_ascii=True,
    ))


if __name__ == "__main__":
    main()

