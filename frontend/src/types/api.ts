export type { TokenResponse } from './auth';
export type { ChatRequest, ChatResponse, StreamChatChunk, StreamChatError } from './ai';

export type ApiErrorPayload = {
  error_code?: string;
  message: string;
  details?: unknown;
};
