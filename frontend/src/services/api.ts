import axios from "axios";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api/v1";

export const api = axios.create({
  baseURL: API_BASE,
  headers: {
    "Content-Type": "application/json",
  },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("examsphere_access_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    if (error.response?.status === 401 && !original._retry && !original.url?.includes("/auth/login/")) {
      original._retry = true;
      const refresh = localStorage.getItem("examsphere_refresh_token");
      if (refresh) {
        try {
          const { data } = await axios.post(`${API_BASE}/auth/refresh/`, { refresh });
          localStorage.setItem("examsphere_access_token", data.access);
          if (data.refresh) {
            localStorage.setItem("examsphere_refresh_token", data.refresh);
          }
          original.headers.Authorization = `Bearer ${data.access}`;
          return api(original);
        } catch {
          localStorage.removeItem("examsphere_access_token");
          localStorage.removeItem("examsphere_refresh_token");
          localStorage.removeItem("examsphere_user");
          window.location.href = "/login";
        }
      }
    }
    return Promise.reject(error);
  }
);

export function downloadWithAuth(url: string, filename: string) {
  return api.get(url, { responseType: "blob" }).then((res) => {
    const blobUrl = window.URL.createObjectURL(new Blob([res.data]));
    const a = document.createElement("a");
    a.href = blobUrl;
    a.setAttribute("download", filename);
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(blobUrl);
  });
}
