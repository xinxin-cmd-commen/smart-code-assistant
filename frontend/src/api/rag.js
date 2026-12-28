/** 知识库 / 文档接口封装。 */

import { getJSON, postJSON, deleteJSON, postForm } from "./http";

export const listDocuments = (tag) =>
  getJSON(`/api/rag/documents${tag ? `?tag=${encodeURIComponent(tag)}` : ""}`);

export const deleteDocument = (id) => deleteJSON(`/api/rag/documents/${id}`);

export const ingestPath = (payload) => postJSON("/api/rag/ingest/path", payload);
export const parsePath = (payload) => postJSON("/api/rag/parse/path", payload);

export function ingestUpload(file, tags) {
  const fd = new FormData();
  fd.append("file", file);
  fd.append("tags", tags || "");
  return postForm("/api/rag/ingest/upload", fd);
}

export function parseUpload(file) {
  const fd = new FormData();
  fd.append("file", file);
  return postForm("/api/rag/parse/upload", fd);
}

export const searchDocs = (q) =>
  getJSON(`/api/rag/search?q=${encodeURIComponent(q)}`);
