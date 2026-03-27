# Codebase Chat Assistant (FastAPI + LangChain + Ollama + FAISS)

A local-first chat assistant for uploaded code repositories. Upload a ZIP of source code and ask questions about it using local Ollama models.

## Features
- Upload a `.zip` project
- Extract and filter source files automatically
- Split code into intelligent chunks
- Generate embeddings with Ollama locally
- Store and retrieve vectors with FAISS
- Ask questions over code context via LLM
- Return grounded answers with source snippets

## Prerequisites

1. **Python 3.10 or higher**
   ```bash
   python --version
   ```

2. **Ollama** (local LLM runtime)
   - Download from: https://ollama.ai
   - Install and run: `ollama serve`
   - Keep it running in background

3. **Git** (optional, for cloning)

## Step-by-Step Setup

### 1. Clone or Download Project
```bash
cd /home/enigmatix/code_assitant
```

### 2. Create Python Virtual Environment
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Start Ollama Service (in a separate terminal)
```bash
ollama serve
```

### 5. Pull Required Ollama Models (one-time setup)

In a new terminal while `ollama serve` is running:

```bash
# Pull embedding model (for semantic search)
ollama pull nomic-embed-text

# Pull chat model (for answering questions)
ollama pull qwen2.5:1.5b
```

You can verify models are installed:
```bash
ollama list
```

Expected output:
```
NAME                    ID              SIZE      MODIFIED
nomic-embed-text:latest ...             274 MB    ...
qwen2.5:1.5b            ...             986 MB    ...
```

### 6. Run the Application
```bash
cd /home/enigmatix/code_assitant
source .venv/bin/activate
python main.py
```

Expected output:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
```

### 7. Open in Browser
Open `http://127.0.0.1:8000` in your web browser.

## Usage

1. **Prepare your project** (optional cleanup):
   - Remove large folders: `node_modules/`, `.git/`, `venv/`, etc.
   - Create a ZIP of your source code

2. **Upload**:
   - Enter a Project ID (e.g., `my_project`)
   - Select your `.zip` file
   - Click "Upload and Index"
   - Wait for indexing to complete

3. **Ask Questions**:
   - Type a question in the textarea
   - Click "Ask"
   - View answer + source code snippets
   - Ask more questions; history persists

4. **Clear History**:
   - Upload a new project (chat history auto-clears)
   - Or refresh browser

## Upload Limits

- **Maximum ZIP file size**: 50 MB
- **Maximum file size (per file in ZIP)**: 1.5 MB
- **Supported file types**: `.py`, `.js`, `.ts`, `.tsx`, `.jsx`, `.html`, `.css`, `.json`, `.md`, `.yml`, `.yaml`
- **Excluded directories**: `.git`, `node_modules`, `venv`, `.venv`, `__pycache__`, `dist`, `build`, `.idea`

## Project Structure

```
codebase_assistant/
├── app/
│   ├── main.py                 # FastAPI app entry point
│   ├── config.py               # Configuration (models, limits, paths)
│   ├── routes/
│   │   └── chat.py             # /upload-code and /chat endpoints
│   ├── services/
│   │   ├── file_filter.py      # File filtering logic
│   │   ├── code_loader.py      # Code file loading
│   │   ├── embedding_service.py # FAISS + embeddings
│   │   └── rag_service.py      # RAG chat pipeline
│   ├── templates/
│   │   ├── index.html          # Main UI
│   │   └── chat.html           # Chat page
│   └── static/
│       ├── app.js              # Frontend logic
│       └── styles.css          # Styling
├── scripts/
│   └── test_e2e.py             # End-to-end test
├── uploads/                    # Extracted project files (auto-created)
├── vectorstore/                # FAISS indices (auto-created)
├── main.py                     # Application runner
├── requirements.txt            # Python dependencies
└── README.md                   # This file
```

## API Endpoints

### `POST /upload-code`
Upload and index a ZIP file.

**Request** (multipart/form-data):
```
project_id: "my_project"
file: <demo_project.zip>
```

**Response** (200 OK):
```json
{
  "project_id": "my_project",
  "files_indexed": 5,
  "chunks_created": 24,
  "skipped_files": [],
  "vectorstore_path": "/path/to/vectorstore/my_project",
  "duration_ms": 1250
}
```

### `POST /chat`
Ask a question about the indexed project.

**Request** (application/json):
```json
{
  "project_id": "my_project",
  "question": "What does the add function do?",
  "top_k": 4
}
```

**Response** (200 OK):
```json
{
  "project_id": "my_project",
  "answer": "The add function takes two integers and returns their sum.",
  "sources": [
    {
      "path": "math_utils.py",
      "snippet": "def add(a: int, b: int) -> int:\n    return a + b"
    }
  ]
}
```

## Troubleshooting

### "Connection refused" on startup
- Ensure Ollama is running: `ollama serve` in another terminal
- Check Ollama is listening on `http://localhost:11434`

### "Model 'qwen2.5:1.5b' not found"
- Pull the model: `ollama pull qwen2.5:1.5b`
- Wait for download to complete

### "No supported code files found in ZIP"
- ZIP must contain at least one `.py`, `.js`, `.ts`, `.html`, `.css`, `.json`, `.md`, `.yml`, or `.yaml` file
- Remove binary/compiled files

### "ZIP file too large"
- Maximum ZIP size is 50 MB
- Exclude `node_modules/`, `.git/`, `dist/`, etc. before zipping

### Chat is slow
- First question is slower (model warming up)
- `qwen2.5:1.5b` is small; for faster responses reduce question complexity
- For more accurate answers, consider `qwen2.5:7b` or larger models

## Testing

Run end-to-end test:
```bash
source .venv/bin/activate
python scripts/test_e2e.py
```

Expected output:
```
[OK] Health endpoint is up
[OK] Upload/index completed
[OK] Chat completed with answer + sources

E2E PASSED
```

## Configuration

Edit `app/config.py` to customize:

```python
OLLAMA_BASE_URL = "http://localhost:11434"  # Ollama server URL
EMBED_MODEL = "nomic-embed-text"             # Embedding model name
CHAT_MODEL = "qwen2.5:1.5b"                  # Chat model name
MAX_UPLOAD_ZIP_SIZE = 50_000_000             # Max ZIP size in bytes
MAX_FILE_SIZE_BYTES = 1_500_000              # Max per-file size
CHUNK_SIZE = 1200                            # Code chunk size for splitting
CHUNK_OVERLAP = 200                          # Chunk overlap for context
TOP_K = 4                                    # Number of sources to retrieve
```

## Notes

- This is a **local-first MVP** — no cloud services, no API keys needed
- All data stays on your machine (uploads, vectors, chat history)
- Chat history persists in session; cleared on page refresh or new upload
- Indexing is synchronous; large projects may take a few seconds
- For production use, consider:
  - Background indexing jobs
  - Streaming chat responses (WebSocket/SSE)
  - Multi-user authentication
  - Persistent session storage

## Future Enhancements

- [ ] GitHub repo URL upload (instead of ZIP)
- [ ] Incremental re-indexing (changed files only)
- [ ] Streaming responses (SSE)
- [ ] Multi-project workspace
- [ ] Session persistence
- [ ] Code syntax highlighting in sources
- [ ] Custom system prompts
- [ ] Hybrid search (keyword + semantic)

## License

MIT (Free to use locally)

## Support

For issues or questions:
1. Check Ollama is running: `ollama serve`
2. Verify models are installed: `ollama list`
3. Check logs in terminal where `python main.py` is running
4. Review errors in browser console (F12 → Console tab)

