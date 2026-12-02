import { useState } from "react";
import { useAuth } from "../auth";

export default function AuthPage({ onDone }: { onDone: () => void }) {
  const { login, register } = useAuth();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setError("");
    try {
      if (mode === "login") await login(email, password);
      else await register(email, name, password);
      onDone();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    }
  }

  return (
    <div className="single-column narrow">
      <h1>{mode === "login" ? "Log in" : "Create your account"}</h1>
      <form onSubmit={submit} className="stack">
        {mode === "register" && (
          <label>
            Name
            <input value={name} onChange={(event) => setName(event.target.value)} required />
          </label>
        )}
        <label>
          Email
          <input
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
          />
        </label>
        <label>
          Password
          <input
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
            minLength={8}
          />
        </label>
        {error && <p className="error">{error}</p>}
        <button type="submit" className="primary-button">
          {mode === "login" ? "Log in" : "Register"}
        </button>
      </form>
      <p className="muted">
        {mode === "login" ? "New to KnowShare? " : "Already have an account? "}
        <button
          className="link-button"
          onClick={() => setMode(mode === "login" ? "register" : "login")}
        >
          {mode === "login" ? "Register" : "Log in"}
        </button>
      </p>
      <p className="muted">The first account registered on a fresh install is the moderator.</p>
    </div>
  );
}
