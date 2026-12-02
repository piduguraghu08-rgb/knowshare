import { useEffect, useState } from "react";
import { api, type Question, type Topic } from "../api";
import { useAuth } from "../auth";

export default function HomeFeed({
  onOpenQuestion,
}: {
  onOpenQuestion: (id: number) => void;
}) {
  const { user } = useAuth();
  const [questions, setQuestions] = useState<Question[]>([]);
  const [topics, setTopics] = useState<Topic[]>([]);
  const [variant, setVariant] = useState<string>("");
  const [error, setError] = useState("");
  const [newTopic, setNewTopic] = useState("");

  async function load() {
    try {
      const [feed, topicList, flags] = await Promise.all([
        api.feed(),
        api.topics(),
        api.flags(),
      ]);
      setQuestions(feed);
      setTopics(topicList);
      setVariant(flags.feed_ranking_variant);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load the feed");
    }
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user]);

  async function toggleFollow(topicId: number) {
    await api.followTopic(topicId);
    load();
  }

  async function addTopic(event: React.FormEvent) {
    event.preventDefault();
    if (!newTopic.trim()) return;
    await api.createTopic(newTopic.trim());
    setNewTopic("");
    load();
  }

  async function upvote(questionId: number) {
    if (!user) {
      setError("Log in to upvote.");
      return;
    }
    const result = await api.vote("question", questionId);
    setQuestions((prev) =>
      prev.map((q) => (q.id === questionId ? { ...q, vote_count: result.vote_count } : q)),
    );
  }

  return (
    <div className="layout">
      <section className="main-column">
        <h1>Your feed</h1>
        {variant && (
          <p className="muted">
            Ranking is personalized from the topics you follow, your votes, and your reading
            history. Your feed experiment group: <strong>{variant}</strong>.
          </p>
        )}
        {error && <p className="error">{error}</p>}
        {questions.length === 0 && !error && (
          <p className="muted">No questions yet. Be the first to ask one.</p>
        )}
        {questions.map((question) => (
          <article key={question.id} className="card">
            <div className="card-row">
              <button className="vote-button" onClick={() => upvote(question.id)} title="Upvote">
                ▲ {question.vote_count}
              </button>
              <div>
                <button
                  className="link-button title-link"
                  onClick={() => {
                    api.logEvent("click", question.id);
                    onOpenQuestion(question.id);
                  }}
                >
                  {question.title}
                </button>
                <p className="muted">
                  {question.topic_name ? `${question.topic_name} · ` : ""}
                  {question.answer_count} answers · asked by {question.author_name}
                </p>
                <p>{question.body}</p>
              </div>
            </div>
          </article>
        ))}
      </section>
      <aside className="side-column">
        <h2>Topics</h2>
        {topics.length === 0 && <p className="muted">No topics yet.</p>}
        {topics.map((topic) => (
          <div key={topic.id} className="topic-row">
            <span>{topic.name}</span>
            {user && (
              <button className="small-button" onClick={() => toggleFollow(topic.id)}>
                {topic.is_followed ? "Following" : "Follow"}
              </button>
            )}
          </div>
        ))}
        {user && (
          <form onSubmit={addTopic} className="stack">
            <input
              value={newTopic}
              onChange={(event) => setNewTopic(event.target.value)}
              placeholder="New topic name"
            />
            <button type="submit" className="small-button">
              Add topic
            </button>
          </form>
        )}
        {!user && <p className="muted">Log in to follow topics and personalize your feed.</p>}
      </aside>
    </div>
  );
}
