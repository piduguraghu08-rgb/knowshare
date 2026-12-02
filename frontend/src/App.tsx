import { useState } from "react";
import { AuthProvider, useAuth } from "./auth";
import HomeFeed from "./pages/HomeFeed";
import QuestionDetail from "./pages/QuestionDetail";
import AskQuestion from "./pages/AskQuestion";
import ModerationQueue from "./pages/ModerationQueue";
import AuthPage from "./pages/AuthPage";

type View =
  | { name: "feed" }
  | { name: "question"; id: number }
  | { name: "ask" }
  | { name: "moderation" }
  | { name: "auth" };

function Shell() {
  const { user, logout } = useAuth();
  const [view, setView] = useState<View>({ name: "feed" });

  return (
    <div>
      <header className="topbar">
        <button className="brand" onClick={() => setView({ name: "feed" })}>
          KnowShare
        </button>
        <nav className="nav">
          <button className="link-button" onClick={() => setView({ name: "feed" })}>
            Feed
          </button>
          {user && (
            <button className="link-button" onClick={() => setView({ name: "ask" })}>
              Ask a question
            </button>
          )}
          {user?.is_moderator && (
            <button className="link-button" onClick={() => setView({ name: "moderation" })}>
              Moderation queue
            </button>
          )}
          {user ? (
            <>
              <span className="muted">
                {user.name}
                {user.is_moderator ? " (moderator)" : ""}
              </span>
              <button className="link-button" onClick={logout}>
                Log out
              </button>
            </>
          ) : (
            <button className="link-button" onClick={() => setView({ name: "auth" })}>
              Log in
            </button>
          )}
        </nav>
      </header>
      <main className="page">
        {view.name === "feed" && (
          <HomeFeed onOpenQuestion={(id) => setView({ name: "question", id })} />
        )}
        {view.name === "question" && (
          <QuestionDetail questionId={view.id} onBack={() => setView({ name: "feed" })} />
        )}
        {view.name === "ask" &&
          (user ? (
            <AskQuestion
              onCreated={(id) =>
                id ? setView({ name: "question", id }) : setView({ name: "feed" })
              }
            />
          ) : (
            <AuthPage onDone={() => setView({ name: "ask" })} />
          ))}
        {view.name === "moderation" &&
          (user?.is_moderator ? (
            <ModerationQueue />
          ) : (
            <p className="muted">Moderator access is required to see this page.</p>
          ))}
        {view.name === "auth" && <AuthPage onDone={() => setView({ name: "feed" })} />}
      </main>
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <Shell />
    </AuthProvider>
  );
}
