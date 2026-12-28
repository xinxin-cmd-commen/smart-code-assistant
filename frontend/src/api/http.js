/** 后端接口通用 fetch 封装。 */

async function parseError(resp) {
  const data = await resp.json().catch(() => ({}));
  return new Error(data.detail || resp.statusText || `请求失败（${resp.status}）`);
}

async function request(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }
  const resp = await fetch(path, { ...options, headers });
  if (!resp.ok) throw await parseError(resp);
  return resp.json();
}

export const getJSON = (path) => request(path);
export const postJSON = (path, body) =>
  request(path, { method: "POST", body: JSON.stringify(body || {}) });
export const patchJSON = (path, body) =>
  request(path, { method: "PATCH", body: JSON.stringify(body || {}) });
export const deleteJSON = (path) => request(path, { method: "DELETE" });
export const postForm = (path, formData) =>
  request(path, { method: "POST", body: formData });
