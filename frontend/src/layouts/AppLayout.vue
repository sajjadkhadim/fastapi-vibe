<script setup lang="ts">
import { RouterLink, RouterView, useRouter } from 'vue-router';

import { useAuthStore } from '../stores/auth';

const router = useRouter();
const authStore = useAuthStore();

function handleLogout() {
  authStore.logout();
  router.push('/login');
}
</script>

<template>
  <div class="app-shell">
    <header class="topbar">
      <div class="brand">
        FastAPI Vibe - Chat
      </div>
      <nav
        class="nav"
        aria-label="Primary navigation"
      >
        <RouterLink to="/home">
          Home
        </RouterLink>
        <RouterLink to="/home/chat">
          AI Chat
        </RouterLink>
        <button
          type="button"
          class="logout-button"
          @click="handleLogout"
        >
          Logout
        </button>
      </nav>
    </header>

    <main class="page-content">
      <RouterView />
    </main>
  </div>
</template>
