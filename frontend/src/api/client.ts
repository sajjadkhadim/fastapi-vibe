import axios from 'axios';

import { useAuthStore } from '../stores/auth';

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

function clearAuthenticationState() {
  const authStore = useAuthStore();
  authStore.logout();
  localStorage.removeItem('fastapi_vibe_access_token');
  localStorage.removeItem('fastapi_vibe_token');
}

const statusMessageMap: Record<number, string> = {
  400: 'The request could not be processed.',
  401: 'Authentication required',
  403: 'You do not have permission to perform this action.',
  404: 'The requested resource was not found.',
  422: 'The submitted data is invalid.',
  500: 'Something went wrong. Please try again.',
  503: 'The service is temporarily unavailable.',
  504: 'Request timed out. Please try again.',
};

export type NormalizedApiError = {
  status?: number;
  errorCode?: string;
  message: string;
  details?: unknown;
};

export function normalizeApiError(error: unknown, fallbackMessage = 'Something went wrong. Please try again.'): NormalizedApiError {
  const responseLike = typeof error === 'object' && error !== null && 'response' in error
    ? (error as { response?: { status?: number; data?: Record<string, unknown> } }).response
    : undefined;
  const payload = responseLike?.data ?? (axios.isAxiosError(error) ? error.response?.data as Record<string, unknown> | undefined : undefined);
  const status = responseLike?.status ?? (axios.isAxiosError(error) ? error.response?.status : undefined);
  const backendMessage = typeof payload?.message === 'string' ? payload.message : undefined;
  const backendErrorCode = typeof payload?.error_code === 'string' ? payload.error_code : undefined;
  const details = payload && 'details' in payload ? payload.details : undefined;

  if (status && status in statusMessageMap) {
    return {
      status,
      errorCode: backendErrorCode,
      message: backendMessage || statusMessageMap[status],
      details,
    };
  }

  if (axios.isAxiosError(error) && error.code === 'ECONNABORTED') {
    return {
      status,
      message: 'Request timed out. Please try again.',
      details,
    };
  }

  if (axios.isAxiosError(error) && !error.response) {
    return {
      status,
      message: 'Unable to connect to the server.',
      details,
    };
  }

  if (typeof error === 'object' && error !== null && 'message' in error && typeof (error as { message?: string }).message === 'string') {
    const learnedMessage = (error as { message: string }).message;
    const lowerMessage = learnedMessage.toLowerCase();

    if (lowerMessage.includes('timeout') || lowerMessage.includes('timed out')) {
      return { message: 'Request timed out. Please try again.' };
    }

    if (lowerMessage.includes('network') || lowerMessage.includes('failed to fetch') || lowerMessage.includes('fetch')) {
      return { message: 'Unable to connect to the server.' };
    }

    if (backendMessage) {
      return { status, errorCode: backendErrorCode, message: backendMessage, details };
    }

    return { status, message: learnedMessage || fallbackMessage };
  }

  if (error instanceof Error) {
    const lowerMessage = error.message.toLowerCase();

    if (lowerMessage.includes('timeout') || lowerMessage.includes('timed out')) {
      return { message: 'Request timed out. Please try again.' };
    }

    if (lowerMessage.includes('network') || lowerMessage.includes('failed to fetch') || lowerMessage.includes('fetch')) {
      return { message: 'Unable to connect to the server.' };
    }

    if (backendMessage) {
      return { status, errorCode: backendErrorCode, message: backendMessage, details };
    }

    return { status, message: error.message || fallbackMessage };
  }

  return { message: fallbackMessage };
}

apiClient.interceptors.request.use((config) => {
  const token = getStoredToken();

  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error: unknown) => {
    if (axios.isAxiosError(error) && error.response?.status === 401) {
      clearAuthenticationState();

      if (window.location.pathname !== '/login') {
        window.location.assign('/login');
      }
    }

    return Promise.reject(error);
  },
);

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

  try {
    const response = await fetch(url, {
      ...init,
      headers,
    });

    if (!response.ok) {
      const errorPayload = await response.json().catch(() => null);
      throw new Error(normalizeApiError({
        response: {
          status: response.status,
          data: errorPayload,
        },
      }).message);
    }

    return response.json() as Promise<T>;
  } catch (error) {
    if (error instanceof Error) {
      throw new Error(normalizeApiError(error).message);
    }

    throw new Error(normalizeApiError(error).message);
  }
}

export default apiClient;
