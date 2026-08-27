<script setup lang="ts">
import { ref } from 'vue';
import { useRouter } from 'vue-router';

import { normalizeApiError } from '../api/client';
import { useAuthStore } from '../stores/auth';

const router = useRouter();
const authStore = useAuthStore();

const username = ref('');
const password = ref('');
const isSubmitting = ref(false);
const errorMessage = ref('');

async function handleSubmit() {
  const trimmedUsername = username.value.trim();
  const trimmedPassword = password.value.trim();

  if (!trimmedUsername || !trimmedPassword) {
    errorMessage.value = 'Username and password are required.';
    return;
  }

  isSubmitting.value = true;
  errorMessage.value = '';

  try {
    await authStore.login(trimmedUsername, trimmedPassword);
    await router.push({ name: 'home' });
  } catch (error) {
    const normalizedError = normalizeApiError(error, 'Unable to sign in right now.');

    if (normalizedError.status === 401 || normalizedError.message.toLowerCase().includes('credentials')) {
      errorMessage.value = normalizedError.message || 'Invalid credentials';
      return;
    }

    errorMessage.value = normalizedError.message || 'Unable to sign in right now.';
  } finally {
    isSubmitting.value = false;
  }
}
</script>

<template>
  <main class="auth-page">
    <section class="auth-card">
      <p class="eyebrow">
        FastAPI Vibe
      </p>
      <h1>Sign in</h1>

      <form @submit.prevent="handleSubmit">
        <label for="username">Username</label>
        <input
          id="username"
          v-model="username"
          name="username"
          type="text"
          autocomplete="username"
        >

        <label for="password">Password</label>
        <input
          id="password"
          v-model="password"
          name="password"
          type="password"
          autocomplete="current-password"
        >

        <button
          type="submit"
          :disabled="isSubmitting"
        >
          {{ isSubmitting ? 'Signing in...' : 'Login' }}
        </button>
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
