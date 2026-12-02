import { useEffect, useState } from "react";
import { api, type Topic } from "../api";

export default function AskQuestion({
  onCreated,
}: {
  onCreated: (questionId: number | null) => void;
}) {
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [topicId, setTopicId] = useState<number | null>(null);
  const [topics, setTopics] = useState<Topic[]>([]);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    api.topics().then(setTopics).catch(() => undefined);
  }, []);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setError("");
    try {
      const question = await api.createQuestion(title.trim(), body.trim(), topicId);
      if (question.status === "pending_review") {
        setNotice(
          "Your question was sent to the moderation review queue. It will appear in the feed once a moderator approves it.",
        );
        setTitle("");
        setBody("");
        return;
      }
      onCreated(question.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not post the question");
    }
  }

  return (
    <div className="single-column">
      <h1>Ask a question</h1>
      <form onSubmit={submit} className="stack">
        <label>
          Title
          <input
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            placeholder="What do you want to know?"
            required
            minLength={5}
          />
        </label>
        <label>
          Details
          <textarea
            rows={6}
            value={body}
            onChange={(event) => setBody(event.target.value)}
            placeholder="Add context that helps people answer well."
          />
        </label>
        <label>
          Topic
          <select
            value={topicId ?? ""}
            onChange={(event) =>
              setTopicId(event.target.value ? Number(event.target.value) : null)
            }
          >
            <option value="">No topic</option>
            {topics.map((topic) => (
              <option key={topic.id} value={topic.id}>
                {topic.name}
              </option>
            ))}
          </select>
        </label>
        {notice && <p className="notice">{notice}</p>}
        {error && <p className="error">{error}</p>}
        <button type="submit" className="primary-button">
          Post question
        </button>
      </form>
    </div>
  );
}
