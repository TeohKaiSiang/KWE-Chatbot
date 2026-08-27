import { authFetch } from "./auth.js";
import { parseSSEBuffer } from "./sse.js";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

function normalizeMode(mode) {
  return mode === "worker" ? "worker" : "customer";
}

function sessionBase(mode) {
  return `${API_BASE}/api/${normalizeMode(mode)}/sessions`;
}

export async function createSession(mode) {
  const res = await authFetch(sessionBase(mode), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
  });

  if (!res.ok) {
    throw new Error(`Failed to create ${normalizeMode(mode)} session: ${res.status}`);
  }

  return res.json();
}

export async function deleteSession(mode, sessionId) {
  const res = await authFetch(`${sessionBase(mode)}/${sessionId}`, {
    method: "DELETE",
  });

  if (!res.ok) {
    throw new Error(`Failed to delete ${normalizeMode(mode)} session: ${res.status}`);
  }

  return res.json();
}

export async function fetchSessions(mode) {
  const res = await authFetch(sessionBase(mode));

  if (!res.ok) {
    throw new Error(`Failed to get ${normalizeMode(mode)} sessions: ${res.status}`);
  }

  return res.json();
}

export async function fetchDefaultSession(mode) {
  const res = await authFetch(`${sessionBase(mode)}/default`);
  if (!res.ok) {
    throw new Error(`Failed to get ${normalizeMode(mode)} default session: ${res.status}`);
  }
  return res.json();
}

export async function fetchHistory(mode, sessionId) {
  const res = await authFetch(`${sessionBase(mode)}/${sessionId}/history`);
  if (!res.ok) {
    throw new Error(`Failed to get ${normalizeMode(mode)} history: ${res.status}`);
  }
  return res.json();
}

async function streamChatRequest(
  endpoint,
  message,
  sessionId,
  { onToken, onSessionId, onError, onDone } = {}
) {
  const res = await authFetch(`${API_BASE}${endpoint}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, session_id: sessionId }),
  });

  if (!res.ok) {
    let detail = `Request failed: ${res.status}`;
    try {
      const errorBody = await res.json();
      if (errorBody?.detail) {
        detail =
          typeof errorBody.detail === "string"
            ? errorBody.detail
            : JSON.stringify(errorBody.detail);
      }
    } catch {
      // Keep the status-based message for non-JSON failures.
    }
    throw new Error(detail);
  }

  if (!res.body) {
    throw new Error("Streaming response body is unavailable.");
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let doneReceived = false;

  const handleEvent = ({ event, data }) => {
    if (event === "session") {
      if (data?.session_id) onSessionId?.(data.session_id);
      return;
    }

    if (event === "token" || event === "message") {
      // Render only explicit token payloads. Tool results are ignored.
      if (typeof data?.token === "string" && data.token) {
        onToken?.(data.token);
      }
      return;
    }

    if (event === "error") {
      const errorMessage = data?.error || "Agent streaming error";
      onError?.(errorMessage);
      throw new Error(errorMessage);
    }

    if (event === "done") {
      doneReceived = true;
      onDone?.();
    }
  };

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const parsed = parseSSEBuffer(buffer);
    buffer = parsed.remainder;

    for (const event of parsed.events) {
      handleEvent(event);
    }
  }

  buffer += decoder.decode();
  if (buffer.trim()) {
    const parsed = parseSSEBuffer(`${buffer}\n\n`);
    for (const event of parsed.events) {
      handleEvent(event);
    }
  }

  if (!doneReceived) onDone?.();
}


export function streamCustomerChat(message, sessionId, callbacks = {}) {
  return streamChatRequest(
    "/api/customer/chat/stream",
    message,
    sessionId,
    callbacks
  );
}

export function streamWorkerChat(message, sessionId, callbacks = {}) {
  return streamChatRequest(
    "/api/worker/chat/stream",
    message,
    sessionId,
    callbacks
  );
}

// Temporary compatibility export for older callers.
export const streamChat = streamWorkerChat;
