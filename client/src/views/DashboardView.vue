<template>
  <div class="dashboard-page">
    <header class="dash-header">
      <span class="auth-logo">✦ Rendszer</span>
      <button class="btn-logout" :disabled="auth.loading" @click="handleLogout">
        <span v-if="auth.loading" class="spinner"></span>
        Kijelentkezés
      </button>
    </header>

    <main class="dash-content">
      <div class="welcome-card">
        <p class="welcome-eyebrow">Bejelentkezve</p>
        <h1 class="welcome-title">Szia, {{ auth.user?.name }}! 👋</h1>
        <p class="welcome-sub">{{ auth.user?.email }}</p>
      </div>
    </main>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const router = useRouter()

async function handleLogout() {
  await auth.logout()
  router.push({ name: 'Login' })
}
</script>

<style scoped>
.dashboard-page {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background:
    radial-gradient(ellipse 60% 50% at 80% 20%, rgba(124,107,175,0.1) 0%, transparent 70%),
    var(--bg);
}

.dash-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20px 32px;
  border-bottom: 1px solid var(--border);
  background: var(--surface);
}

.btn-logout {
  padding: 8px 18px;
  background: transparent;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  color: var(--text-muted);
  font-family: 'DM Sans', sans-serif;
  font-size: 14px;
  cursor: pointer;
  transition: border-color var(--transition), color var(--transition);
}

.btn-logout:hover:not(:disabled) {
  border-color: var(--accent);
  color: var(--accent);
}

.dash-content {
  flex: 1;
  display: grid;
  place-items: center;
  padding: 40px 24px;
}

.welcome-card {
  text-align: center;
  padding: 52px 48px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  max-width: 480px;
  width: 100%;
}

.welcome-eyebrow {
  font-size: 11px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--accent);
  margin-bottom: 12px;
}

.welcome-title {
  font-family: 'DM Serif Display', serif;
  font-size: 32px;
  font-weight: 400;
  margin-bottom: 8px;
}

.welcome-sub {
  font-size: 14px;
  color: var(--text-muted);
}
</style>