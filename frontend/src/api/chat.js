/** 会话管理与 SSE 流式对话。 */

import { getJSON, postJSON, patchJSON, deleteJSON } from "./http";

/** 沙箱执行代码（支持 python/node/powershell），返回执行结果。 */
export const executeCode = (code, language = "python") =>
  postJSON("/api/execute", { code, language });

export const listSessions = () => getJSON("/api/sessions");
export const createSession = (title) => postJSON("/api/sessions", { title });
export const renameSession = (id, title) => patchJSON(`/api/sessions/${id}`, { title });
export const deleteSession = (id) => deleteJSON(`/api/sessions/${id}`);
export const getSession = (id) => getJSON(`/api/sessions/${id}`);

/**
 * 流式对话：逐条解析 SSE 事件回调 onEvent。
 * 事件类型：meta / delta / done / error。
 */
export async function streamChat(sessionId, message, onEvent) {
  const resp = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, message }),
  });
  if (!resp.ok) {
    const data = await resp.json().catch(() => ({}));
    throw new Error(data.detail || `请求失败（${resp.status}）`);
  }

  const reader = resp.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const events = buffer.split("\n\n");
    buffer = events.pop() || "";
    for (const evt of events) {
      const line = evt.split("\n").find((l) => l.startsWith("data: "));
      if (!line) continue;
      const payload = line.slice(6).trim();
      if (!payload || payload === "[DONE]") continue;
      onEvent(JSON.parse(payload));
    }
  }
}
