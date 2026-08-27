import { computed } from 'vue';

import { useAuthStore } from '../stores/auth';

export function useAuth() {
  const authStore = useAuthStore();

  return {
    accessToken: computed(() => authStore.accessToken),
    isAuthenticated: computed(() => authStore.isAuthenticated),
    setToken: (token: string | null) => authStore.setToken(token),
    login: authStore.login,
    logout: authStore.logout,
  };
}
