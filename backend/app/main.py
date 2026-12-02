from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine
from .routers import assist, auth, events, feed, flags, moderation, questions, topics, votes

Base.metadata.create_all(bind=engine)

app = FastAPI(title="KnowShare API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(topics.router)
app.include_router(questions.router)
app.include_router(votes.router)
app.include_router(feed.router)
app.include_router(moderation.router)
app.include_router(assist.router)
app.include_router(events.router)
app.include_router(flags.router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "knowshare"}
