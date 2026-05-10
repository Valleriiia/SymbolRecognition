import axios from "axios";

const api = axios.create({
  baseURL: "http://localhost:5000/api",
});

export const predictFromFile = (file) => {
  const form = new FormData();
  form.append("image", file);
  return api.post("/predict/upload", form);
};

export const predictFromCanvas = (blob) => {
  const form = new FormData();
  form.append("image", blob, "canvas.png");
  return api.post("/predict/canvas", form);
};

export const getSymbols = (category = "") => {
  const params = category ? { category } : {};
  return api.get("/symbols", { params });
};

export const getSymbol = (id) => api.get(`/symbols/${id}`);

export const getCategories = () => api.get("/symbols/meta/categories");

export const getHistory = () => api.get("/history");

export const deleteHistory = (id) => api.delete(`/history/${id}`);