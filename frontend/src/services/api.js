import axios from "axios";

const api = axios.create({ baseURL: "/api" });

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

export const authApi = {
  login: (email, password) => api.post("/auth/login", { email, password }),
  register: (payload) => api.post("/auth/register", payload),
};

export const complaintsApi = {
  create: (formData) =>
    api.post("/complaints", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    }),
  list: (params) => api.get("/complaints", { params }),
  get: (id) => api.get(`/complaints/${id}`),
  updateStatus: (id, status) => api.patch(`/complaints/${id}/status`, { status }),
  citizenConfirm: (id, resolved) => api.post(`/complaints/${id}/citizen-confirm`, { resolved }),
  verifyRepair: (id, formData) =>
    api.post(`/complaints/${id}/verify-repair`, formData, {
      headers: { "Content-Type": "multipart/form-data" },
    }),
};

export const dashboardApi = {
  commandCenter: () => api.get("/dashboard/command-center"),
  accountability: () => api.get("/dashboard/accountability"),
  corruptionFlags: () => api.get("/dashboard/corruption-flags"),
  ask: (question) => api.post("/dashboard/ask", { question }),
};

export const officersApi = {
  list: (department) => api.get("/officers", { params: { department } }),
  myWorkOrders: () => api.get("/officers/me/work-orders"),
  setAvailability: (id, is_available) => api.patch(`/officers/${id}/availability`, { is_available }),
  approveBudget: (workOrderId) => api.post(`/officers/work-orders/${workOrderId}/approve-budget`),
};

export default api;
