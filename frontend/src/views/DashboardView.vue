<script setup lang="ts">
import { RouterLink } from 'vue-router';
import { useAuth } from '../composables/useAuth';

const { logout } = useAuth();

function handleLogout() {
  logout();
  window.location.href = '/login';
}
</script>

<template>
  <main class="page-shell">
    <section class="card dashboard-card">
      <div class="header-row">
        <div>
          <p class="eyebrow">
            Dashboard
          </p>
          <h1>Welcome back</h1>
        </div>
        <button
          class="secondary"
          @click="handleLogout"
        >
          Log out
        </button>
      </div>

      <div class="stats-grid">
        <div class="stat-box">
          <span>System</span>
          <strong>Healthy</strong>
        </div>
        <div class="stat-box">
          <span>Model</span>
          <strong>Ollama</strong>
        </div>
        <div class="stat-box">
          <span>Route</span>
          <strong>/dashboard</strong>
        </div>
      </div>

      <nav class="nav-actions">
        <RouterLink to="/chat">
          Open chat
        </RouterLink>
      </nav>
    </section>
  </main>
</template>
