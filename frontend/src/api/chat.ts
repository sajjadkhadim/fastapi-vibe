import type { ChatRequest, ChatResponse } from '../types/api';

import apiClient from './client';

export async function sendChatMessage(message: string): Promise<ChatResponse> {
  const payload: ChatRequest = { message };

  const response = await apiClient.post<ChatResponse>('/ai/chat', payload);
  return response.data;
}

export async function streamChatMessage(message: string) {
  const response = await apiClient.post('/ai/chat/stream', { message }, {
    responseType: 'stream',
  });

  return response;
}
