# ChemChat

ChemChat is a chemistry-focused chat application for molecular image understanding. It combines a Next.js frontend with a FastAPI backend, session persistence, image upload, multimodal model calls, and an early RAG path over a local benchmark set of chemistry paper metadata and extracted molecule figures.

The current project is suitable for local development, internal demos, and continued team development. Some RAG pieces are intentionally still in progress and are listed below.

## Features

### Implemented

- User registration and login with JWT authentication.
- Chat session creation, session list, and message history.
- Image upload for chemistry questions.
- Multimodal model call through DashScope-compatible API.
- Mock model response when `DASHSCOPE_API_KEY` is not configured.
- Session context and memory support for follow-up questions.
- Answer card UI with molecular formula, SMILES, confidence, token usage, and latency.
- Response mode selector in the chat composer:
  - `模型回答`: directly returns the model recognition result.
  - `RAG 回答`: runs the current RAG retrieval path and returns source evidence.
- Initial benchmark RAG service:
  - Parses `benchmark/benchmark_filtered.md`.
  - Uses `benchmark/extracted_images/` as the qualified image source.
  - Returns figure id, page number, caption, original molecule description, source line range, and image URL.
  - Provides `/api/rag/ingest/benchmark` and `/api/rag/search` endpoints.

### Partially Implemented

- RAG currently uses text/keyword overlap over parsed benchmark records, not a persistent vector database.
- Uploaded images are first interpreted by the multimodal model, then the recognized text fields are used for retrieval.
- Benchmark figure images are displayed from `benchmark/extracted_images/`, but there is not yet image-to-image retrieval.
- RAG logs are included in model call payloads, but a dedicated `rag_query_logs` table is not yet implemented.

### Not Yet Implemented

- PostgreSQL `pgvector` or Qdrant vector storage.
- Dense embedding generation for captions, descriptions, full paper chunks, or images.
- True image-to-image retrieval between uploaded molecular images and extracted benchmark figures.
- PDF full-text chunking and page-level text retrieval.
- Cross-encoder or model-based reranking.
- RDKit-based SMILES canonicalization, InChIKey matching, and molecular fingerprint similarity.
- Admin UI for uploading new papers and rebuilding the RAG index.
- Team/private knowledge-base permissions.
- Automated benchmark metrics such as Recall@K and MRR.

## Tech Stack

- Frontend: Next.js 14, React 18, TypeScript, CSS modules/global CSS.
- Backend: FastAPI, SQLAlchemy, PostgreSQL, Pydantic Settings.
- Auth: JWT with `python-jose`.
- Model API: DashScope-compatible multimodal endpoint.
- Current RAG source: local markdown and images under `benchmark/`.

## Project Structure

```text
chemchat/
  app/                         Next.js pages
  components/                  Chat UI components
  lib/                         Frontend API client and shared types
  backend/
    app/
      routes/                  FastAPI routers
      services/                Model, context, memory, and RAG services
      models.py                SQLAlchemy models
      schemas.py               Pydantic schemas
    requirements.txt
  benchmark/
    benchmark_filtered.md      Figure captions and molecule descriptions
    extracted_images/          Local-only qualified images, not committed
    *.pdf                      Local-only papers, not committed
  RAG接入需求分析.md
  会话记忆与上下文管理需求分析.md
```

## Local Development

### 1. Start PostgreSQL

Use an existing PostgreSQL instance, or start one with Docker:

```powershell
docker run --name chemchat-postgres -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=chemchat -p 5432:5432 -d postgres:16
```

### 2. Configure Backend Environment

Copy the example file:

```powershell
cd backend
Copy-Item .env.example .env
```

Edit `.env`:

```text
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/chemchat
JWT_SECRET_KEY=replace-with-local-secret
DEFAULT_USERNAME=demo
DEFAULT_PASSWORD=demo123456
DEFAULT_MODEL_NAME=qwen3.6-plus
DASHSCOPE_API_KEY=
DASHSCOPE_BASE_URL=https://dashscope.aliyuncs.com/api/v1
UPLOAD_DIR=uploads
BENCHMARK_DIR=../benchmark
FRONTEND_ORIGIN=http://localhost:3000
```

Do not commit `.env` or real API keys.

### 3. Prepare Local Benchmark Data

The GitHub repository does not store benchmark PDFs or extracted image assets. Team members should obtain the data package from the shared project storage and place it locally as:

```text
benchmark/
  benchmark_filtered.md
  extracted_images/
  *.pdf
```

The code expects `BENCHMARK_DIR` to point to that local directory. The default is `../benchmark` when the backend is started from `backend/`.

### 4. Install Backend Dependencies

The project is currently verified with the conda environment `qwen_eval`.

```powershell
conda activate qwen_eval
cd backend
pip install -r requirements.txt
```

If PowerShell does not activate conda cleanly, use:

```powershell
conda run -n qwen_eval pip install -r backend/requirements.txt
```

### 5. Start Backend

Run from the `backend/` directory:

```powershell
conda run -n qwen_eval uvicorn app.main:app --reload --port 8000
```

Open API docs:

```text
http://localhost:8000/docs
```

### 6. Install and Start Frontend

Run from the repository root:

```powershell
npm install
npm run dev
```

Open:

```text
http://localhost:3000
```

Default login:

```text
username: demo
password: demo123456
```

## RAG Usage

The current RAG mode is available in the chat composer. Select `RAG 回答`, upload a molecular image, and send the question.

Current retrieval flow:

```text
uploaded image
  -> multimodal model recognition
  -> molecular formula / SMILES / keywords
  -> keyword retrieval over benchmark_filtered.md records
  -> return caption, molecule description, page, line range, and image
```

Important limitation: the current version does not yet compare the uploaded image directly against `benchmark/extracted_images/`. That image-to-image retrieval path is planned but not implemented.

Useful RAG endpoints:

```text
POST /api/rag/ingest/benchmark
POST /api/rag/search
```

## Verification

Frontend lint:

```powershell
npm run lint
```

Backend dependency smoke test:

```powershell
conda run -n qwen_eval python -c "import fastapi, sqlalchemy, pydantic_settings, httpx; print('backend deps ok')"
```

Benchmark RAG smoke test:

```powershell
cd backend
conda run -n qwen_eval python -c "from app.services.rag_service import get_rag_service; s=get_rag_service(); print(s.ingest_benchmark(force=True)); r=s.search(text='Pt(IV) hydroxido axial ligands', keywords=['Pt(IV)','hydroxido ligand'], top_k=1); print(r['hits'][0]['figure_id'], r['hits'][0]['image_path'])"
```

Expected top hit currently includes `article_1_img_12` and an image path under `extracted_images/article_1/`.

## GitHub Setup and Team Collaboration

### 1. Prepare the Repository

From the project root:

```powershell
git init
git status
```

Review the files before committing:

```powershell
git status --short
```

Make sure these are not committed:

```text
.env
backend/.env
node_modules/
.next/
backend/uploads/
__pycache__/
*.pyc
benchmark/*.pdf
benchmark/extracted_images/
benchmark/extracted_images_complete/
```

The default team policy is to exclude benchmark PDFs and extracted images from Git. Share those assets through a separate data drive, object storage bucket, or internal release artifact. Keep lightweight metadata, scripts, and documentation in Git.

### 2. Create the First Commit

```powershell
git add .
git status --short
git commit -m "Initial ChemChat project"
```

### 3. Create a GitHub Repository

On GitHub:

1. Create a new repository, for example `chemchat`.
2. Do not initialize it with a README if you already committed this local README.
3. Copy the remote URL.

Connect local repository:

```powershell
git branch -M main
git remote add origin https://github.com/<your-org-or-user>/chemchat.git
git push -u origin main
```

### 4. Recommended Branch Workflow

Use `main` as the stable branch. Develop features on short-lived branches:

```powershell
git checkout -b feature/rag-vector-store
git add .
git commit -m "Add pgvector RAG storage"
git push -u origin feature/rag-vector-store
```

Then open a pull request on GitHub.

Recommended branch names:

```text
feature/rag-image-retrieval
feature/pdf-ingest
fix/auth-token-expiry
docs/setup-guide
```

### 5. Collaboration Rules

- Use pull requests for all non-trivial changes.
- Require at least one teammate review before merging.
- Run `npm run lint` before opening a PR.
- Keep secrets in `.env`, never in committed files.
- Keep benchmark PDFs and extracted images outside Git unless the team deliberately changes the data policy.
- Write PR descriptions with:
  - What changed.
  - How it was tested.
  - Known limitations.

### 6. Protect Secrets

If any real key was committed before, rotate it immediately. Removing it from the latest commit is not enough once it has been pushed to GitHub.

Use `.env.example` only for safe placeholder values.

## Roadmap

- Replace keyword RAG with `pgvector` or Qdrant.
- Add image-to-image retrieval over `benchmark/extracted_images/`.
- Add PDF text extraction and chunk indexing.
- Add RDKit-based chemical structure validation.
- Add automated benchmark evaluation.
- Add ingestion APIs for new papers and metadata files.
- Add CI checks for frontend lint and backend import tests.
