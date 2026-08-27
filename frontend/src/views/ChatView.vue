<script setup lang="ts">
import { ref } from 'vue';
import axios from 'axios';

import { sendChatMessage } from '../api/chat';

type ChatMessage = {
  id: number;
  role: 'user' | 'assistant';
  text: string;
};

const draftMessage = ref('');
const messages = ref<ChatMessage[]>([
  {
    id: 1,
    role: 'assistant',
    text: 'Hello! Ask me anything about the app or the backend.',
  },
]);
const isSending = ref(false);
const errorMessage = ref('');

async function handleSubmit() {
  const trimmedMessage = draftMessage.value.trim();

  if (!trimmedMessage || isSending.value) {
    return;
  }

  const userMessage: ChatMessage = {
    id: Date.now(),
    role: 'user',
    text: trimmedMessage,
  };

  messages.value.push(userMessage);
  draftMessage.value = '';
  errorMessage.value = '';
  isSending.value = true;

  try {
    const response = await sendChatMessage(trimmedMessage);
    messages.value.push({
      id: Date.now() + 1,
      role: 'assistant',
      text: response.message,
    });
  } catch (error) {
    let nextError = 'Unable to reach the AI chat service right now.';

    if (axios.isAxiosError(error)) {
      const serverMessage = error.response?.data?.detail ?? error.response?.data?.message;
      nextError = typeof serverMessage === 'string' ? serverMessage : nextError;
    }

    errorMessage.value = nextError;
  } finally {
    isSending.value = false;
  }
}

function handleClear() {
  messages.value = [
    {
      id: Date.now(),
      role: 'assistant',
      text: 'Conversation cleared. Ask me anything else.',
    },
  ];
  errorMessage.value = '';
}
</script>

<template>
  <main class="page-content">
    <section class="chat-card">
      <div class="chat-header">
        <div>
          <p class="eyebrow">
            AI Chat
          </p>
          <h1>Ask the model</h1>
        </div>
        <button
          type="button"
          class="secondary-button"
          @click="handleClear"
        >
          Clear
        </button>
      </div>

      <div
        class="chat-thread"
        aria-live="polite"
      >
        <div
          v-for="message in messages"
          :key="message.id"
          class="message-row"
          :class="`message-row--${message.role}`"
        >
          <div
            class="message-bubble"
            :class="`message-bubble--${message.role}`"
          >
            {{ message.text }}
          </div>
        </div>
      </div>

      <form
        class="chat-form"
        @submit.prevent="handleSubmit"
      >
        <textarea
          v-model="draftMessage"
          rows="4"
          placeholder="Type your message here..."
          :disabled="isSending"
        />

        <div class="actions-row">
          <button
            type="submit"
            :disabled="isSending || !draftMessage.trim()"
          >
            {{ isSending ? 'Sending...' : 'Send message' }}
          </button>
        </div>
      </form>

      <p
        v-if="errorMessage"
        class="error-message"
        aria-live="polite"
      >
        {{ errorMessage }}
      </p>
    </section>
  </main>
</template>
