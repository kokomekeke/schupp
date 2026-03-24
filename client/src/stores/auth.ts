import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

const API = '/api'

export const useAuthStore = defineStore('auth', () => {
  const user = ref(null)
  const loading = ref(false)
  const error = ref(null)

  const isLoggedIn = computed(() => !!user.value)

  // Aktuális felhasználó betöltése (oldal újratöltésekor)
  async function fetchMe() {
    try {
      const res = await fetch(`${API}/me`, { credentials: 'include' })
      if (res.ok) {
        const data = await res.json()
        user.value = data.user
      }
    } catch {
      user.value = null
    }
  }

  async function login(email, password, remember = false) {
    loading.value = true
    error.value = null
    try {
      const res = await fetch(`${API}/login`, {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password, remember }),
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.error || 'Bejelentkezési hiba')
      user.value = data.user
      return { success: true }
    } catch (err) {
      error.value = err.message
      return { success: false, message: err.message }
    } finally {
      loading.value = false
    }
  }

  async function signup(name, email, password) {
    loading.value = true
    error.value = null
    try {
      const res = await fetch(`${API}/signup`, {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, email, password }),
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.error || 'Regisztrációs hiba')
      return { success: true, message: data.message }
    } catch (err) {
      error.value = err.message
      return { success: false, message: err.message }
    } finally {
      loading.value = false
    }
  }

  async function logout() {
    loading.value = true
    try {
      await fetch(`${API}/logout`, {
        method: 'POST',
        credentials: 'include',
      })
    } finally {
      user.value = null
      loading.value = false
    }
  }

  function clearError() {
    error.value = null
  }

  return { user, loading, error, isLoggedIn, fetchMe, login, signup, logout, clearError }
})