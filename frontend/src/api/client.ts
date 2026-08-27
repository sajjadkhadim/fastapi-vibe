import axios from 'axios';

const rawBaseUrl = import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000';

const apiClient = axios.create({
  baseURL: rawBaseUrl.endsWith('/api/v1') ? rawBaseUrl : `${rawBaseUrl}/api/v1`,
  headers: {
    'Content-Type': 'application/json',
  },
});

function getStoredToken() {
  return localStorage.getItem('fastapi_vibe_access_token') ?? localStorage.getItem('fastapi_vibe_token');
}

apiClient.interceptors.request.use((config) => {
  const token = getStoredToken();

  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  return config;
});

export async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  const baseUrl = rawBaseUrl.endsWith('/api/v1') ? rawBaseUrl : rawBaseUrl;
  const normalizedPath = path.startsWith('/') ? path : `/${path}`;
  const url = normalizedPath.includes('/api/v1/')
    ? `${baseUrl}${normalizedPath}`
    : `${baseUrl}/api/v1${normalizedPath}`;
  const token = getStoredToken();
  const headers = new Headers(init.headers ?? {});

  headers.set('Content-Type', 'application/json');

  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  const response = await fetch(url, {
    ...init,
    headers,
  });

  if (!response.ok) {
    const errorPayload = await response.json().catch(() => null);
    throw new Error(
      errorPayload?.detail ?? errorPayload?.message ?? `Request failed with status ${response.status}`,
    );
  }

  return response.json() as Promise<T>;
}

export default apiClient;
