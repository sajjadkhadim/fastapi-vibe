import { apiRequest } from './client';
import type { ChatRequest, ChatResponse } from '../types/api';

export async function sendChatMessage(message: string): Promise<ChatResponse> {
  const payload: ChatRequest = { message };

  return apiRequest<ChatResponse>('/api/v1/ai/chat', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function streamChatMessage(message: string) {
  return fetch(`${import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000'}/api/v1/ai/chat/stream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${localStorage.getItem('fastapi_vibe_token') ?? ''}`,
    },
    body: JSON.stringify({ message }),
  });
}
