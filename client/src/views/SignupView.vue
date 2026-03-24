<template>
  <div class="auth-page">
    <div class="auth-card">
      <div class="auth-logo">Rendszer</div>

      <h1 class="auth-title">Fiók létrehozása</h1>
      <p class="auth-sub">Regisztrálj és kezd el a használatot</p>

      <div v-if="auth.error" class="alert alert-error">{{ auth.error }}</div>
      <div v-if="localError" class="alert alert-error">{{ localError }}</div>

      <form @submit.prevent="handleSignup" novalidate>
        <div class="form-group">
          <label class="form-label" for="name">Teljes név</label>
          <input
            id="name"
            v-model="form.name"
            type="text"
            class="form-input"
            :class="{ error: touched.name && !form.name }"
            placeholder="Kovács Béla"
            autocomplete="name"
            @blur="touched.name = true"
          />
        </div>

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
            :class="{ error: touched.password && passwordTooShort }"
            placeholder="Legalább 6 karakter"
            autocomplete="new-password"
            @blur="touched.password = true"
          />
          <p v-if="touched.password && passwordTooShort" class="field-hint error-hint">
            A jelszónak legalább 6 karakter hosszúnak kell lennie.
          </p>
        </div>

        <div class="form-group" style="margin-bottom: 24px;">
          <label class="form-label" for="confirm">Jelszó megerősítése</label>
          <input
            id="confirm"
            v-model="form.confirm"
            type="password"
            class="form-input"
            :class="{ error: touched.confirm && !passwordsMatch }"
            placeholder="••••••••"
            autocomplete="new-password"
            @blur="touched.confirm = true"
          />
          <p v-if="touched.confirm && !passwordsMatch" class="field-hint error-hint">
            A jelszavak nem egyeznek.
          </p>
        </div>

        <button type="submit" class="btn-primary" :disabled="auth.loading">
          <span v-if="auth.loading" class="spinner"></span>
          {{ auth.loading ? 'Regisztráció…' : 'Regisztráció' }}
        </button>
      </form>

      <p class="auth-divider">
        Már van fiókod?
        <RouterLink to="/login">Jelentkezz be</RouterLink>
      </p>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref, computed, onMounted } from 'vue'
import { useRouter, RouterLink } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const router = useRouter()

const form = reactive({ name: '', email: '', password: '', confirm: '' })
const touched = reactive({ name: false, email: false, password: false, confirm: false })
const localError = ref('')

const passwordTooShort = computed(() => form.password.length > 0 && form.password.length < 6)
const passwordsMatch   = computed(() => form.password === form.confirm)

onMounted(() => auth.clearError())

async function handleSignup() {
  touched.name     = true
  touched.email    = true
  touched.password = true
  touched.confirm  = true
  localError.value = ''

  if (!form.name || !form.email || !form.password || !form.confirm) return
  if (passwordTooShort.value) return
  if (!passwordsMatch.value) {
    localError.value = 'A jelszavak nem egyeznek.'
    return
  }

  const result = await auth.signup(form.name, form.email, form.password)
  if (result.success) {
    router.push({ name: 'Login', query: { registered: '1' } })
  }
}
</script>

<style scoped>
.field-hint {
  font-size: 12px;
  margin-top: 5px;
}
.error-hint { color: #e8a0a0; }
</style>