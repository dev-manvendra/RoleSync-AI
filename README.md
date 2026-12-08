# RoleSync AI

RoleSync AI is a resume-to-job matching app that ranks roles by semantic fit, not just keyword overlap. Upload or paste a resume, refine preferences through chat, and get ranked matches with plain-English explanations.

## What It Does

- **Resume parsing**: Extracts a structured profile (skills, experience, locations, work mode, target roles) from PDF, DOCX, TXT, or MD resumes.
- **Preference-aware chat**: Updates the candidate profile from natural language (e.g. "remote only", "hybrid in Bengaluru", "more FastAPI roles").
- **Semantic job matching**: Embeds the candidate profile and retrieves similar jobs from PostgreSQL + pgvector.
- **Explainable ranking**: Scores each role using semantic similarity, skill overlap, and location/work-mode fit, then generates a short "why it fits" explanation.
- **Demo mode**: The frontend can run standalone with built-in sample data when no backend URL is configured.

## How It Works

1. The client sends resume text/file to `POST /api/resume/parse`.
2. The backend extracts resume text (`pypdf` / `python-docx`) and uses an LLM (structured tool output) to build a `Profile`.
3. `POST /api/chat` updates the profile from conversation history while preserving known facts.
4. `POST /api/match` embeds the profile, retrieves nearest jobs via pgvector cosine distance, computes a final score, and returns ranked matches.
5. The UI displays matched/missing skills, a score ring, and an explanation for each job.

### Scoring

Final score is a weighted blend:

- `45%` semantic similarity (embedding distance mapped to a configurable range)
- `30%` skill overlap (with basic skill normalization/aliases)
- `25%` preference fit (`60%` work mode + `40%` location)

## Tech Stack

**Frontend (`client/`)**
- React 18 + Vite
- Tailwind CSS
- Lucide icons

**Backend (`server/`)**
- FastAPI + Uvicorn
- Pydantic / pydantic-settings
- OpenAI-compatible client (for chat + embeddings)
- PostgreSQL + pgvector (`psycopg`, `pgvector`)
- `pypdf` and `python-docx` for resume extraction

## Project Structure

```text
.
├── client/                 # React frontend (Vite)
│   ├── src/
│   │   ├── components/     # UI panels/cards
│   │   ├── lib/api.js      # Backend client (auto demo mode when no API URL)
│   │   ├── lib/mock.js     # Local demo data + mock matching logic
│   │   └── App.jsx
│   └── package.json
├── server/                 # FastAPI backend
│   ├── app/
│   │   ├── main.py         # API routes, CORS, rate limiting, error handling
│   │   ├── ai.py           # LLM prompts/structured outputs (extract, chat, explain)
│   │   ├── matching.py     # Retrieval + ranking + explanation caching
│   │   ├── scoring.py      # Pure scoring helpers
│   │   ├── llm.py          # OpenAI-compatible chat/embedding calls
│   │   ├── resume.py       # PDF/DOCX/TXT/MD text extraction
│   │   ├── db.py           # pgvector pool + job search query
│   │   ├── schemas.py      # API and LLM schemas
│   │   └── config.py       # Environment settings
│   ├── scripts/
│   │   ├── init_db.py      # Creates jobs table + vector index
│   │   ├── check_llm.py    # Verifies model/embedding connectivity
│   │   └── seed.py         # Generates or imports jobs and embeds them
│   ├── requirements.txt
│   └── render.yaml
└── README.md
```

## Quick Start (Frontend Only, Demo Mode)

The UI works without the backend.

```bash
cd client
npm install
npm run dev
```

Open the local Vite URL shown in the terminal. Demo mode uses sample jobs and local mock parsing/matching.

## Full Local Setup (Frontend + Backend)

### Prerequisites

- Node.js 18+
- Python 3.12+ (recommended)
- PostgreSQL with `pgvector` available
- An OpenAI-compatible API key for chat + embeddings (Gemini OpenAI-compatible endpoint works with the default config)

### 1. Backend setup

```bash
cd server
python -m venv .venv
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# macOS/Linux
# source .venv/bin/activate

pip install -r requirements.txt
```

Create `server/.env`:

```env
DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DBNAME

# Chat model (OpenAI-compatible)
LLM_API_KEY=your_api_key
LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
LLM_MODEL=gemini-2.5-flash

# Embeddings (falls back to LLM_API_KEY if EMBED_API_KEY is empty)
EMBED_API_KEY=
EMBED_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
EMBED_MODEL=gemini-embedding-001
EMBED_DIM=768

# App
ALLOWED_ORIGINS=http://localhost:5173
RATE_LIMIT_PER_MIN=40
MAX_UPLOAD_MB=5
MAX_RESUME_CHARS=20000
SIM_FLOOR=0.50
SIM_CEIL=0.85
```

Initialize the database and seed jobs:

```bash
python -m scripts.init_db
python -m scripts.check_llm
python -m scripts.seed --count 120
```

Notes:
- `seed.py` caches generated jobs to `server/generated_jobs.json` before embedding, so progress is not lost on failures.
- Use `--file your_jobs.json` to import your own job dataset (JSON list matching the job schema).
- Use `--regen` to ignore the cache and regenerate jobs.

Run the API:

```bash
uvicorn app.main:app --reload
```

API will be available at `http://localhost:8000` (health check: `GET /health`).

### 2. Frontend setup

```bash
cd client
npm install
```

Create `client/.env`:

```env
VITE_API_URL=http://localhost:8000
```

Start the frontend:

```bash
npm run dev
```

## API

Base URL: `http://localhost:8000`

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Health check + job count |
| `POST` | `/api/resume/parse` | Parse resume from multipart `file` or JSON `{ "text": "..." }` |
| `POST` | `/api/chat` | Update profile/preferences from chat messages |
| `POST` | `/api/match` | Return ranked job matches for a profile |

### Request/Response Shapes (frontend contract)

```ts
Profile = {
  name: string
  headline: string
  skills: string[]
  years: number | null
  locations: string[]
  workMode: "remote" | "hybrid" | "onsite" | "any"
}

Job = {
  id: string
  title: string
  company: string
  location: string
  mode: "remote" | "hybrid" | "onsite"
  salary?: string
  apply_url: string
  score: number            // 0-100
  matched_skills: string[]
  missing_skills: string[]
  explanation: string
}
```

## Deployment

### Frontend (Vercel)
- Import the repo in Vercel
- Framework preset: **Vite**
- Root directory: `client`
- Set `VITE_API_URL` to your deployed backend URL

### Backend (Render)
- `server/render.yaml` is included
- Set environment variables in Render (`DATABASE_URL`, `LLM_API_KEY`, `ALLOWED_ORIGINS`, etc.)
- Start command uses: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

## Notes & Limitations

- Rate limiting is in-memory (per process) and intended for demo protection, not distributed production enforcement.
- Match explanations are cached in memory for repeated profile/job combinations.
- Demo mode parsing in the frontend supports pasted text and `.txt/.md` files; the backend supports PDF/DOCX/TXT/MD.
- If embedding/ranking quality feels off, tune `SIM_FLOOR` and `SIM_CEIL` for your embedding model and dataset.
- CORS origins are controlled by `ALLOWED_ORIGINS` (comma-separated).

## License

No license file is currently included in this repository.
