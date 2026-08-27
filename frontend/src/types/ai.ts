export type ChatRequest = {
  message: string;
};

export type ChatResponse = {
  message: string;
  model: string;
};

export type StreamChatChunk = {
  message?: string;
  model?: string;
};

export type StreamChatError = {
  error_code?: string;
  message: string;
  details?: unknown;
};
