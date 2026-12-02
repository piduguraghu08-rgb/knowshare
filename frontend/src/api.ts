export interface User {
  id: number;
  email: string;
  name: string;
  is_moderator: boolean;
}

export interface Topic {
  id: number;
  name: string;
  slug: string;
  description: string;
  is_followed: boolean;
}

export interface Question {
  id: number;
  author_id: number;
  author_name: string;
  topic_id: number | null;
  topic_name: string | null;
  title: string;
  body: string;
  status: string;
  moderation_score: number;
  vote_count: number;
  answer_count: number;
  feed_score: number | null;
  created_at: string | null;
}

export interface Answer {
  id: number;
  question_id: number;
  author_id: number;
  author_name: string;
  body: string;
  status: string;
  moderation_score: number;
  vote_count: number;
  created_at: string | null;
}

export interface SimilarAnswer {
  answer_id: number;
  question_id: number;
  question_title: string;
  snippet: string;
  similarity: number;
}

export interface AssistResult {
  outline: string[];
  draft: string;
  similar_answers: SimilarAnswer[];
  provider: string;
}

export interface ModerationItem {
  item_type: "question" | "answer";
  item_id: number;
  author_id: number;
  author_name: string;
  title: string | null;
  body: string;
  moderation_score: number;
  moderation_reasons: string[];
  created_at: string | null;
}

const TOKEN_KEY = "knowshare_token";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const response = await fetch(`/api${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {}),
    },
  });
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      if (body && body.detail) detail = String(body.detail);
    } catch {
      /* keep default message */
    }
    throw new Error(detail);
  }
  return (await response.json()) as T;
}

export const api = {
  register: (email: string, name: string, password: string) =>
    request<{ access_token: string; user: User }>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, name, password }),
    }),
  login: (email: string, password: string) =>
    request<{ access_token: string; user: User }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  me: () => request<User>("/auth/me"),
  feed: () => request<Question[]>("/feed"),
  topics: () => request<Topic[]>("/topics"),
  createTopic: (name: string, description = "") =>
    request<Topic>("/topics", {
      method: "POST",
      body: JSON.stringify({ name, description }),
    }),
  followTopic: (topicId: number) =>
    request<{ topic_id: number; following: boolean }>(`/topics/${topicId}/follow`, {
      method: "POST",
    }),
  question: (id: number) => request<Question>(`/questions/${id}`),
  answers: (questionId: number) => request<Answer[]>(`/questions/${questionId}/answers`),
  createQuestion: (title: string, body: string, topicId: number | null) =>
    request<Question>("/questions", {
      method: "POST",
      body: JSON.stringify({ title, body, topic_id: topicId }),
    }),
  createAnswer: (questionId: number, body: string) =>
    request<Answer>(`/questions/${questionId}/answers`, {
      method: "POST",
      body: JSON.stringify({ body }),
    }),
  vote: (targetType: "question" | "answer", targetId: number) =>
    request<{ vote_count: number; voted: boolean }>("/votes", {
      method: "POST",
      body: JSON.stringify({ target_type: targetType, target_id: targetId }),
    }),
  assist: (questionId: number | null, questionText: string | null) =>
    request<AssistResult>("/assist/answer-outline", {
      method: "POST",
      body: JSON.stringify({ question_id: questionId, question_text: questionText }),
    }),
  moderationQueue: () => request<ModerationItem[]>("/moderation/queue"),
  moderate: (itemType: "question" | "answer", itemId: number, action: "approve" | "remove") =>
    request<ModerationItem>(`/moderation/${itemType}/${itemId}`, {
      method: "POST",
      body: JSON.stringify({ action }),
    }),
  logEvent: (eventType: string, questionId?: number, answerId?: number) =>
    request("/events", {
      method: "POST",
      body: JSON.stringify({
        event_type: eventType,
        question_id: questionId ?? null,
        answer_id: answerId ?? null,
        metadata: {},
      }),
    }).catch(() => undefined),
  flags: () =>
    request<{ feed_ranking_variant: string; flags: Record<string, boolean> }>("/flags"),
};
