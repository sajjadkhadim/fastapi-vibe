<script setup lang="ts">
import { useRouter } from 'vue-router';

const router = useRouter();

function goToChat() {
  router.push('/home/chat');
}
</script>

<template>
  <main class="page-content">
    <section class="home-card">
      <p class="eyebrow">
        Authenticated
      </p>
      <h1>FastAPI Vibe</h1>
      <p>Authenticated successfully.</p>
      <div class="actions-row">
        <button
          type="button"
          @click="goToChat"
        >
          Open AI Chat
        </button>
      </div>
    </section>
  </main>
</template>
