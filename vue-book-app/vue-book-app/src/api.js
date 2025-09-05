// src/api.js
import axios from "axios";

const baseURL = import.meta.env.VITE_API_BASE || "";

export const api = axios.create({
  baseURL,
  headers: { "Content-Type": "application/json" }
});

// --- Books ---
export const getAllBooks = () => api.get("/api/v1/book/get_all").then(r => r.data);

export const getBookDetails = (id) =>
  api.get(`/api/v1/book/details/${id}`).then(r => r.data);

export const uploadBook = (file) => {
  const fd = new FormData();
  fd.append("file", file);
  return api.post("/api/v1/book/upload", fd, {
    headers: { "Content-Type": "multipart/form-data" }
  }).then(r => r.data);
};

export const updateBook = (id, payload) =>
  api.put(`/api/v1/book/update/${id}`, payload).then(r => r.data);

export const getGoogleSuggestions = (id) =>
  api.get(`/api/v1/book/google/${id}`).then(r => r.data);

// Utility to build download URL for anchors/buttons
export const buildDownloadUrl = (id, format) =>
  `${baseURL}/api/v1/book/download/${id}?format=${encodeURIComponent(format)}`;
