import { computed, ref } from 'vue';
import { defineStore } from 'pinia';

import apiClient from '../api/client';

const STORAGE_KEY = 'fastapi_vibe_access_token';

export const useAuthStore = defineStore('auth', () => {
  const accessToken = ref<string | null>(localStorage.getItem(STORAGE_KEY));

  const isAuthenticated = computed(() => Boolean(accessToken.value));

  function setToken(nextToken: string | null) {
    accessToken.value = nextToken;

    if (nextToken) {
      localStorage.setItem(STORAGE_KEY, nextToken);
      return;
    }

    localStorage.removeItem(STORAGE_KEY);
  }

  async function login(username: string, password: string) {
    const response = await apiClient.post('/auth/token', {
      username,
      password,
    });

    const nextToken = response.data.access_token as string;
    setToken(nextToken);
    return nextToken;
  }

  function logout() {
    setToken(null);
  }

  return {
    accessToken,
    isAuthenticated,
    login,
    logout,
  };
});
