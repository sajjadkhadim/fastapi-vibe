<script setup lang="ts">
import { ref } from 'vue';
import { sendChatMessage } from '../api/chat';

const prompt = ref('Hello from the frontend');
const response = ref('');
const loading = ref(false);
const error = ref('');

async function handleChatSubmit() {
  error.value = '';
  response.value = '';
  loading.value = true;

  try {
    const result = await sendChatMessage(prompt.value);
    response.value = `${result.model}: ${result.message}`;
  } catch (err) {
    const message = err instanceof Error ? err.message : 'Unknown chat error';
    error.value = message;
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <main class="page-shell">
    <section class="card chat-card">
      <p class="eyebrow">
        AI Chat
      </p>
      <h1>Ask the model</h1>

      <textarea
        v-model="prompt"
        rows="5"
        placeholder="Type your message here"
      />

      <div class="actions-row">
        <button
          :disabled="loading"
          @click="handleChatSubmit"
        >
          {{ loading ? 'Sending...' : 'Send message' }}
        </button>
      </div>

      <p
        v-if="error"
        class="error"
      >
        {{ error }}
      </p>

      <div
        v-if="response"
        class="response-box"
      >
        <strong>Response</strong>
        <p>{{ response }}</p>
      </div>
    </section>
  </main>
</template>
