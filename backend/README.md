# ChemChat Backend

FastAPI + PostgreSQL backend for login, session persistence, image upload, and single-model chemistry QA.

## 1. Start PostgreSQL

Use an existing PostgreSQL instance, or start one with Docker:

```powershell
docker run --name chemchat-postgres -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=chemchat -p 5432:5432 -d postgres:16
```

## 2. Install backend dependencies

```powershell
cd chemchat/backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 3. Configure environment

Copy `.env.example` to `.env`.

```powershell
Copy-Item .env.example .env
```

Default local values:

```text
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/chemchat
DEFAULT_USERNAME=demo
DEFAULT_PASSWORD=demo123456
```

If `DASHSCOPE_API_KEY` is empty, `/api/chat/send` returns a mock chemistry recognition result. After setting the key, the backend calls the configured VLM endpoint.

## 4. Run API

```powershell
uvicorn app.main:app --reload --port 8000
```

Open:

```text
http://localhost:8000/docs
```

## 5. Run frontend

```powershell
cd chemchat
npm run dev
```

Login:

```text
username: demo
password: demo123456
```

You can also create a new account from:

```text
http://localhost:3000/register
```

## Implemented API

- `POST /api/auth/login`: login and return JWT.
- `POST /api/auth/register`: create user and return JWT.
- `GET /api/auth/me`: get current user.
- `POST /api/sessions`: create a chat session.
- `GET /api/sessions`: list current user's sessions.
- `GET /api/sessions/{session_id}/messages`: list session messages.
- `POST /api/files/upload`: upload chemistry image.
- `POST /api/chat/send`: save user message, call one model, save assistant result.
- `POST /api/agentic/chat/send`: reserved interface for future Agentic cost-saving flow.
