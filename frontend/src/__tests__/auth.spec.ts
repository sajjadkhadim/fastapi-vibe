import { beforeEach, describe, expect, it, vi } from 'vitest';

import { login } from '../api/auth';
import { useAuth } from '../composables/useAuth';

describe('frontend auth foundation', () => {
  beforeEach(() => {
    localStorage.clear();
    vi.clearAllMocks();
  });

  it('stores a token returned by the backend login endpoint', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: true,
        status: 200,
        headers: new Headers({ 'content-type': 'application/json' }),
        json: async () => ({ access_token: 'demo-token', token_type: 'bearer' }),
      }),
    );

    const response = await login('admin', 'super-secret');
    const { setToken } = useAuth();

    setToken(response.access_token);

    expect(response.access_token).toBe('demo-token');
    expect(localStorage.getItem('fastapi_vibe_token')).toBe('demo-token');
  });
});
