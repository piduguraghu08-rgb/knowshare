import { useEffect, useState } from "react";
import { api, type ModerationItem } from "../api";

export default function ModerationQueue() {
  const [items, setItems] = useState<ModerationItem[]>([]);
  const [error, setError] = useState("");

  async function load() {
    try {
      setItems(await api.moderationQueue());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load the queue");
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function act(item: ModerationItem, action: "approve" | "remove") {
    await api.moderate(item.item_type, item.item_id, action);
    load();
  }

  return (
    <div className="single-column">
      <h1>Moderation queue</h1>
      <p className="muted">
        Items whose moderation score crossed the threshold wait here. They stay out of the feed
        until a moderator approves them.
      </p>
      {error && <p className="error">{error}</p>}
      {items.length === 0 && !error && <p className="muted">The queue is empty.</p>}
      {items.map((item) => (
        <article key={`${item.item_type}-${item.item_id}`} className="card">
          <p className="muted">
            {item.item_type} by {item.author_name} · score {item.moderation_score}
          </p>
          {item.title && <h3>{item.title}</h3>}
          <p>{item.body}</p>
          {item.moderation_reasons.length > 0 && (
            <ul className="muted">
              {item.moderation_reasons.map((reason, index) => (
                <li key={index}>{reason}</li>
              ))}
            </ul>
          )}
          <div className="button-row">
            <button className="primary-button" onClick={() => act(item, "approve")}>
              Approve
            </button>
            <button className="danger-button" onClick={() => act(item, "remove")}>
              Remove
            </button>
          </div>
        </article>
      ))}
    </div>
  );
}
