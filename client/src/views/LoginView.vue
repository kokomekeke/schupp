<template>
  <div class="auth-page">
    <div class="auth-card">
      <div class="auth-logo">Rendszer</div>

      <h1 class="auth-title">Üdvözlünk vissza</h1>
      <p class="auth-sub">Jelentkezz be a fiókodba</p>

      <div v-if="auth.error" class="alert alert-error">{{ auth.error }}</div>
      <div v-if="successMsg" class="alert alert-success">{{ successMsg }}</div>

      <form @submit.prevent="handleLogin" novalidate>
        <div class="form-group">
          <label class="form-label" for="email">Email cím</label>
          <input
            id="email"
            v-model="form.email"
            type="email"
            class="form-input"
            :class="{ error: touched.email && !form.email }"
            placeholder="pelda@email.com"
            autocomplete="email"
            @blur="touched.email = true"
          />
        </div>

        <div class="form-group">
          <label class="form-label" for="password">Jelszó</label>
          <input
            id="password"
            v-model="form.password"
            type="password"
            class="form-input"
            :class="{ error: touched.password && !form.password }"
            placeholder="••••••••"
            autocomplete="current-password"
            @blur="touched.password = true"
          />
        </div>

        <label class="checkbox-row">
          <input v-model="form.remember" type="checkbox" />
          <span>Emlékezz rám</span>
        </label>

        <button type="submit" class="btn-primary" :disabled="auth.loading">
          <span v-if="auth.loading" class="spinner"></span>
          {{ auth.loading ? 'Bejelentkezés…' : 'Bejelentkezés' }}
        </button>
      </form>

      <p class="auth-divider">
        Még nincs fiókod?
        <RouterLink to="/signup">Regisztrálj</RouterLink>
      </p>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref, onMounted } from 'vue'
import { useRouter, RouterLink } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const router = useRouter()

const form = reactive({ email: '', password: '', remember: false })
const touched = reactive({ email: false, password: false })
const successMsg = ref('')

onMounted(() => {
  auth.clearError()
  // Üzenet átjövő a signup oldalról
  if (router.currentRoute.value.query.registered) {
    successMsg.value = 'Sikeres regisztráció! Most már bejelentkezhetsz.'
  }
})

async function handleLogin() {
  touched.email = true
  touched.password = true
  if (!form.email || !form.password) return

  const result = await auth.login(form.email, form.password, form.remember)
  if (result.success) {
    await router.push({name: 'Dashboard'})
  }
}
</script>