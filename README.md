# RoleSync AI

**An AI-powered semantic job and resume matcher.** Upload or paste a resume, chat to clarify what you want (remote, location, tech stack), and get jobs ranked by *meaning* instead of keywords, each with a plain-English explanation of why it fits.

**Live demo: https://role-sync-ai-p6em.vercel.app/**

> The backend runs on free tiers. If the site hasn't been used for a while, the first request can take up to a minute while the server wakes up.

![RoleSync AI screenshot](docs/Screenshot.png)

## Why this exists

A keyword search for `react` misses a "frontend engineer who builds UIs with TypeScript" and happily returns jobs that merely mention React once. RoleSync AI compares what a candidate *is* with what a job *needs* using vector embeddings, then asks an LLM to explain each match using only facts from the resume and the posting.

## Features

- **Resume upload or paste:** PDF, DOCX, TXT and MD files, or plain text.
- **Structured extraction:** an LLM tool call turns the resume into JSON (skills, years of experience, locations, work mode, target roles).
- **Conversational preferences:** tell the chat "I'd rather work from home" and the profile and rankings update.
- **Semantic ranking:** pgvector cosine search, re-ranked with skill overlap and preference fit.
- **Explainable matches:** every job shows a 0-100 score, matched skills, skill gaps and a short written reason.
- **Responsive UI:** works on desktop and mobile.
- **Privacy by design:** resumes are never stored. The profile lives in the browser.

## How it works

```mermaid
flowchart LR
    A[Resume file or text] --> B[FastAPI: extract text]
    B --> C[LLM tool call: structured profile JSON]
    C --> D[Embed profile]
    D --> E[(Supabase Postgres + pgvector)]
    E --> F[Top 30+ similar jobs]
    F --> G[Re-rank: semantic + skills + preferences]
    G --> H[LLM: plain-English explanations]
    H --> I[React UI: ranked job cards]
    J[Chat messages] --> K[LLM updates profile] --> D
```

**Scoring:** `score = 45% semantic similarity + 30% skill overlap + 25% work-mode and location fit`. The weights and the similarity calibration live in `server/app/scoring.py` and `server/app/config.py`.

**Cost control:** profile embeddings and explanations are cached, so changing the work-mode toggle re-ranks instantly without new AI calls. If the explanation call fails, the API falls back to template text instead of returning an error. Requests are rate-limited per IP to protect the free API quota.

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React 18, Vite, Tailwind CSS |
| Backend | Python, FastAPI, Uvicorn |
| Database | PostgreSQL with pgvector (Supabase) |
| AI | Google Gemini via the OpenAI-compatible API: embeddings plus tool-calling for structured output |
| Hosting | Vercel (frontend), Render (backend) |

The LLM layer uses the OpenAI SDK against configurable base URLs, so switching to OpenAI or another compatible provider is an environment-variable change, not a code change.

## Project structure

```
RoleSync-AI/
├── client/                 # React + Tailwind frontend
│   └── src/
│       ├── components/     # Chat, resume panel, job cards, score ring
│       └── lib/api.js      # API client
└── server/                 # FastAPI backend
    ├── app/
    │   ├── main.py         # routes, CORS, rate limiting
    │   ├── ai.py           # prompts: extraction, chat, explanations
    │   ├── llm.py          # embeddings + structured output (tool calling with JSON fallback)
    │   ├── matching.py     # vector search, re-ranking, caching
    │   ├── scoring.py      # pure scoring functions
    │   ├── db.py           # connection pool + pgvector search
    │   └── resume.py       # PDF / DOCX / text extraction
    └── scripts/
        ├── init_db.py      # creates the vector extension and jobs table
        ├── seed.py         # LLM-generated sample jobs, embedded and inserted
        └── check_llm.py    # tests your AI connection
```

## API

| Endpoint | Purpose |
|---|---|
| `POST /api/resume/parse` | Multipart file or JSON `{text}`. Returns the structured profile and a greeting. |
| `POST /api/chat` | `{profile, messages}`. Returns a reply and the updated profile. |
| `POST /api/match` | `{profile, limit}`. Returns ranked jobs with scores and explanations. |
| `GET /health` | Health check; returns the number of jobs in the database. |

Interactive docs are served at `/docs` on the backend.

## Run it locally

You need Python 3.12+, Node 18+, a Supabase (or any Postgres with pgvector) database, and a Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).

### Backend

```bash
cd server
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env              # then fill in the values below
python -m scripts.check_llm       # confirms your AI key and models work
python -m scripts.init_db         # creates the table
python -m scripts.seed --count 120
uvicorn app.main:app --reload
```

The API runs at http://localhost:8000.

### Frontend

```bash
cd client
npm install
echo VITE_API_URL=http://localhost:8000 > .env
npm run dev
```

### Backend environment variables

| Variable | Description |
|---|---|
| `DATABASE_URL` | Postgres connection string (Supabase Session pooler recommended) |
| `LLM_API_KEY` | Gemini API key |
| `LLM_MODEL` | Chat model, e.g. `gemini-3.5-flash-lite` |
| `EMBED_MODEL` / `EMBED_DIM` | Embedding model and vector size (`gemini-embedding-001`, `768`) |
| `ALLOWED_ORIGINS` | Comma-separated frontend URLs allowed by CORS |

If you change the embedding model or dimension, drop the `jobs` table, then rerun `init_db` and `seed`.

## Deployment

- **Database:** Supabase project with the `vector` extension, Row Level Security enabled on `jobs`.
- **Backend:** Render web service, root directory `server`, start command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, with the environment variables above.
- **Frontend:** Vercel project, root directory `client`, pointing at the Render URL.
- **Keep-alive:** an UptimeRobot monitor pings `/health` every 5 minutes so the free Render instance doesn't sleep.

## Known limitations

- The job catalog is 120 LLM-generated sample postings, not live listings. The app is designed so a real jobs feed could replace the seed script.
- Free-tier AI quotas are shared by all visitors, so heavy use can temporarily hit rate limits.
- Scanned (image-only) PDFs can't be read. Paste the text instead.

## What I'd build next

- Real job ingestion from a public jobs API
- Hybrid search (BM25 plus vectors) and a reranking model
- Saved searches and shortlist with accounts
- Evaluation set to measure ranking quality (precision@k)