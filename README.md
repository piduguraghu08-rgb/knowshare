# KnowShare: AI-Powered Knowledge Sharing and Q&A Platform

A full stack Q&A web application where users ask questions, publish answers, follow topics, and upvote content, with AI answer assistance, a rule-based content moderation pipeline, a personalized home feed, and built-in experimentation support.

## Architecture

```
frontend/   React + TypeScript (Vite) single-page app
backend/    Python + FastAPI REST API (SQLAlchemy, JWT auth)
database    PostgreSQL in Docker; SQLite by default for local runs and tests
Redis       Optional only. Nothing in the app requires it to run.
```

```
Browser (React SPA)
   |  /api/*  (Vite proxy in dev, nginx proxy in Docker)
   v
FastAPI backend
   |-- /auth          register, login, JWT sessions
   |-- /topics        topics and follows
   |-- /questions     questions and answers (moderation-scored on write)
   |-- /votes         upvotes (toggle), logged as events
   |-- /feed          personalized ranked home feed
   |-- /assist        AI answer outline (similar-answer retrieval + LLM provider)
   |-- /moderation    reviewer queue, approve / remove
   |-- /events        product event logging (view, click, vote, answer_start)
   |-- /flags         feature flags and A/B variant assignment
   v
PostgreSQL (Docker) or SQLite (local default)
```

### How the pieces map to the product ideas

- **Q&A core.** Data model: users, topics, questions, answers, votes, follows. Passwords are hashed with PBKDF2 (standard library), sessions are JWT bearer tokens.
- **AI answer assistance.** `POST /assist/answer-outline` retrieves similar past answers with token-based cosine similarity over stored answers (`app/similarity.py`), then drafts an outline through a provider interface (`app/ai_assist.py`). If `OPENAI_API_KEY` is set, the OpenAI provider is used. Without a key, a local fallback provider builds the outline from the retrieved answers, so the feature works with no external service.
- **Content moderation.** Every question and answer is scored on write by a transparent rule-based scorer (`app/moderation.py`): spam keywords, link count, repetition ratio, very short content, mostly-uppercase text. Each rule adds points and a human-readable reason. Items at or above the threshold (default 0.5) become `pending_review`, stay out of the feed and answer lists, and wait in the moderator queue (`GET /moderation/queue`, `POST /moderation/{type}/{id}` with approve or remove).
- **Personalized feed.** `GET /feed` ranks published questions from followed topics, votes, reading-history topic affinity (from logged view events), and recency (`app/feed.py`). New users get the default control ranking: most-voted recent questions.
- **Experimentation.** Product events are stored in the `events` table. Feature flags live in `app/flags.py`; the feed ranking A/B test assigns each user a stable variant (SHA-256 hash of the user id) that switches between the control and treatment ranking weights. `GET /flags` shows the signed-in user's assignment.
- **Moderator account.** The first account registered on a fresh install is created as the moderator, so the queue is usable immediately.

## Run it locally (no Docker)

Backend (SQLite, zero setup):

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload --port 8000
```

Frontend (separate terminal):

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The Vite dev server proxies `/api` to the backend on port 8000.

Optional: use the real model for AI assist by starting the backend with a key:

```bash
OPENAI_API_KEY=your-key .venv/bin/uvicorn app.main:app --port 8000
```

## Run it with Docker (Postgres)

```bash
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000 (docs at http://localhost:8000/docs)

## Tests

```bash
cd backend
.venv/bin/python -m pytest tests -q
```

The suite runs against a throwaway SQLite database and covers auth, the question/answer flow, voting, moderation routing and moderator actions, the AI assist fallback, feed ranking, flags, and event logging. 28 tests.

Frontend production build (type-checks with `tsc` first):

```bash
cd frontend
npm install
npm run build
```

## Project layout

```
knowshare/
  docker-compose.yml        backend + frontend + Postgres (Redis commented out, optional)
  backend/
    Dockerfile
    requirements.txt
    app/
      main.py                 app wiring, CORS, routers
      config.py               env-based settings (DATABASE_URL, JWT, OPENAI_API_KEY)
      models.py               users, topics, questions, answers, votes, follows, events
      schemas.py              request/response models
      security.py             PBKDF2 password hashing, JWT issue/verify
      moderation.py           rule-based scorer and routing threshold
      similarity.py           token cosine similarity over stored answers
      ai_assist.py            LLM provider interface: OpenAI or local fallback
      feed.py                 feed ranking, control and treatment variants
      flags.py                feature flags and deterministic A/B assignment
      routers/                auth, topics, questions, votes, feed, moderation,
                              assist, events, flags
    tests/                    pytest suite (see above)
  frontend/
    Dockerfile                multi-stage build, served by nginx with /api proxy
    src/
      api.ts                  typed API client
      auth.tsx                auth context (token in localStorage)
      App.tsx                 shell and simple view routing
      pages/
        HomeFeed.tsx          personalized feed + topics sidebar with follow buttons
        QuestionDetail.tsx    answers, voting, answer editor with AI assist button
        AskQuestion.tsx       ask form (shows a notice when routed to moderation)
        ModerationQueue.tsx   reviewer queue with scores, reasons, approve/remove
        AuthPage.tsx          login and register
```
