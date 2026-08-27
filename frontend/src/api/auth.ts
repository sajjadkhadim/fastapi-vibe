import { apiRequest } from './client';
import type { TokenResponse } from '../types/auth';

export async function login(username: string, password: string): Promise<TokenResponse> {
  return apiRequest<TokenResponse>('/api/v1/auth/token', {
    method: 'POST',
    body: JSON.stringify({ username, password }),
  });
}
