import { useEffect, useState } from "react";
import { api, type Answer, type AssistResult, type Question } from "../api";
import { useAuth } from "../auth";

export default function QuestionDetail({
  questionId,
  onBack,
}: {
  questionId: number;
  onBack: () => void;
}) {
  const { user } = useAuth();
  const [question, setQuestion] = useState<Question | null>(null);
  const [answers, setAnswers] = useState<Answer[]>([]);
  const [draft, setDraft] = useState("");
  const [assist, setAssist] = useState<AssistResult | null>(null);
  const [assistLoading, setAssistLoading] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  async function load() {
    try {
      const [q, answerList] = await Promise.all([
        api.question(questionId),
        api.answers(questionId),
      ]);
      setQuestion(q);
      setAnswers(answerList);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load this question");
    }
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [questionId]);

  async function upvoteQuestion() {
    if (!question) return;
    const result = await api.vote("question", question.id);
    setQuestion({ ...question, vote_count: result.vote_count });
  }

  async function upvoteAnswer(answerId: number) {
    const result = await api.vote("answer", answerId);
    setAnswers((prev) =>
      prev.map((a) => (a.id === answerId ? { ...a, vote_count: result.vote_count } : a)),
    );
  }

  async function runAssist() {
    if (!question) return;
    setAssistLoading(true);
    setError("");
    try {
      const result = await api.assist(question.id, null);
      setAssist(result);
      if (!draft.trim()) {
        setDraft(result.outline.join("\n"));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "AI assist failed");
    } finally {
      setAssistLoading(false);
    }
  }

  async function submitAnswer(event: React.FormEvent) {
    event.preventDefault();
    if (!draft.trim()) return;
    setError("");
    try {
      const answer = await api.createAnswer(questionId, draft.trim());
      setDraft("");
      setAssist(null);
      if (answer.status === "pending_review") {
        setNotice(
          "Your answer was sent to the moderation review queue and will appear once approved.",
        );
      } else {
        setNotice("");
        load();
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not post the answer");
    }
  }

  if (error && !question) {
    return (
      <div>
        <button className="link-button" onClick={onBack}>
          ← Back to feed
        </button>
        <p className="error">{error}</p>
      </div>
    );
  }
  if (!question) return <p className="muted">Loading...</p>;

  return (
    <div className="single-column">
      <button className="link-button" onClick={onBack}>
        ← Back to feed
      </button>
      <div className="card-row">
        <button className="vote-button" onClick={upvoteQuestion} title="Upvote">
          ▲ {question.vote_count}
        </button>
        <div>
          <h1>{question.title}</h1>
          <p className="muted">
            {question.topic_name ? `${question.topic_name} · ` : ""}asked by {question.author_name}
          </p>
          <p>{question.body}</p>
        </div>
      </div>

      <h2>{answers.length} answers</h2>
      {answers.map((answer) => (
        <article key={answer.id} className="card">
          <div className="card-row">
            <button
              className="vote-button"
              onClick={() => upvoteAnswer(answer.id)}
              title="Upvote"
            >
              ▲ {answer.vote_count}
            </button>
            <div>
              <p>{answer.body}</p>
              <p className="muted">answered by {answer.author_name}</p>
            </div>
          </div>
        </article>
      ))}

      <h2>Write an answer</h2>
      {!user && <p className="muted">Log in to write an answer.</p>}
      {user && (
        <form onSubmit={submitAnswer} className="stack">
          <div className="row-between">
            <span className="muted">Draft your answer, or let AI assist build an outline first.</span>
            <button
              type="button"
              className="small-button"
              onClick={runAssist}
              disabled={assistLoading}
            >
              {assistLoading ? "Thinking..." : "AI assist"}
            </button>
          </div>
          {assist && (
            <div className="assist-box">
              <p className="muted">
                Outline from the {assist.provider} provider, built from similar past answers:
              </p>
              <ol>
                {assist.outline.map((point, index) => (
                  <li key={index}>{point}</li>
                ))}
              </ol>
              {assist.similar_answers.length > 0 && (
                <>
                  <p className="muted">Similar past answers used:</p>
                  <ul>
                    {assist.similar_answers.map((item) => (
                      <li key={item.answer_id}>
                        <strong>{item.question_title}</strong> (similarity {item.similarity}):{" "}
                        {item.snippet}
                      </li>
                    ))}
                  </ul>
                </>
              )}
            </div>
          )}
          <textarea
            rows={7}
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            placeholder="Share what you know..."
          />
          {notice && <p className="notice">{notice}</p>}
          {error && <p className="error">{error}</p>}
          <button type="submit" className="primary-button">
            Post answer
          </button>
        </form>
      )}
    </div>
  );
}
