export type TokenResponse = {
  access_token: string;
  token_type: string;
};

export type ChatRequest = {
  message: string;
};

export type ChatResponse = {
  message: string;
  model: string;
};

export type ApiErrorPayload = {
  error_code?: string;
  message: string;
  details?: unknown;
};
