<script setup lang="ts">
import { ref } from 'vue';

import { sendChatMessage } from '../api/chat';
import { useAuthStore } from '../stores/auth';

type ChatMessage = {
  id: number;
  role: 'user' | 'assistant';
  text: string;
};

const authStore = useAuthStore();
const draftMessage = ref('');
const messages = ref<ChatMessage[]>([
  {
    id: 1,
    role: 'assistant',
    text: 'Hello! Ask me anything about the app or the backend.',
  },
]);
const isSending = ref(false);
const useStreaming = ref(true);
const errorMessage = ref('');

function getStoredAccessToken(): string | null {
  return localStorage.getItem('fastapi_vibe_access_token') ?? localStorage.getItem('fastapi_vibe_token') ?? authStore.accessToken ?? null;
}

function createAssistantMessage(text = ''): ChatMessage {
  return {
    id: Date.now() + Math.random(),
    role: 'assistant',
    text,
  };
}

function parseStreamLine(rawLine: string): { message?: string; error?: string } | null {
  const trimmedLine = rawLine.trim();

  if (!trimmedLine) {
    return null;
  }

  try {
    const parsed = JSON.parse(trimmedLine) as Record<string, unknown>;

    if (typeof parsed.error_code === 'string') {
      return { error: 'The AI service could not complete the request.' };
    }

    if (typeof parsed.message === 'string') {
      return { message: parsed.message };
    }
  } catch {
    return { error: 'The AI response could not be processed.' };
  }

  return null;
}

async function streamAssistantResponse(prompt: string, assistantMessageId: number) {
  const token = getStoredAccessToken();
  const response = await fetch(`${import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000'}/api/v1/ai/chat/stream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify({ message: prompt }),
  });

  if (!response.ok) {
    if (response.status === 401 || response.status === 403) {
      throw new Error('Your session may have expired. Please sign in again.');
    }

    throw new Error('The AI service could not complete the request.');
  }

  if (!response.body) {
    throw new Error('The AI service did not return a stream.');
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  try {
    while (true) {
      const { value, done } = await reader.read();

      if (done) {
        break;
      }

      buffer += decoder.decode(value, { stream: true });
      const parts = buffer.split(/\r?\n/);
      buffer = parts.pop() ?? '';

      for (const part of parts) {
        const parsed = parseStreamLine(part);

        if (!parsed) {
          continue;
        }

        if (parsed.error) {
          throw new Error(parsed.error);
        }

        const assistantMessage = messages.value.find((message) => message.id === assistantMessageId);
        if (assistantMessage) {
          assistantMessage.text += parsed.message ?? '';
        }
      }
    }

    if (buffer.trim()) {
      const parsed = parseStreamLine(buffer);

      if (parsed?.error) {
        throw new Error(parsed.error);
      }

      if (parsed?.message) {
        const assistantMessage = messages.value.find((message) => message.id === assistantMessageId);
        if (assistantMessage) {
          assistantMessage.text += parsed.message;
        }
      }
    }
  } finally {
    reader.releaseLock();
  }
}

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
    if (useStreaming.value) {
      const assistantMessage = createAssistantMessage('');
      messages.value.push(assistantMessage);
      await streamAssistantResponse(trimmedMessage, assistantMessage.id);
      return;
    }

    const response = await sendChatMessage(trimmedMessage);
    messages.value.push({
      id: Date.now() + 1,
      role: 'assistant',
      text: response.message,
    });
  } catch (error) {
    const sanitizedError = error instanceof Error ? error.message : 'Unable to reach the AI chat service right now.';
    errorMessage.value = sanitizedError;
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
        <label class="mode-toggle">
          <input
            v-model="useStreaming"
            type="checkbox"
          >
          Stream response
        </label>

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
            {{ isSending ? (useStreaming ? 'Thinking...' : 'Sending...') : 'Send message' }}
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
