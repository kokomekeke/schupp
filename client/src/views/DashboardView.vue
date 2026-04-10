<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const router = useRouter()

const isDragging = ref(false)
const files = ref([])
const fileInput = ref(null)
const isUploading = ref(false)
const uploadResult = ref(null)
const uploadError = ref(null)

async function handleLogout() {
  await auth.logout()
  await router.push({ name: 'Login' })
}

function handleDrop(e) {
  isDragging.value = false
  const dropped = Array.from(e.dataTransfer.files).filter(f => f.type === 'application/pdf')
  addFiles(dropped)
}

function handleFileInput(e) {
  const selected = Array.from(e.target.files)
  addFiles(selected)
  e.target.value = ''
}

function addFiles(newFiles) {
  const existing = new Set(files.value.map(f => f.name))
  const unique = newFiles.filter(f => !existing.has(f.name))
  files.value.push(...unique)
}

function removeFile(index) {
  files.value.splice(index, 1)
}

function formatSize(bytes) {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

async function handleUpload() {
  if (!files.value.length || isUploading.value) return

  isUploading.value = true
  uploadResult.value = null
  uploadError.value = null

  try {
    const formData = new FormData()
    files.value.forEach(file => formData.append('pdfs', file))

    const response = await fetch('/v1/tender/analyze', {
      method: 'POST',
      body: formData,
    })

    if (!response.ok) {
      const err = await response.json().catch(() => ({}))
      throw new Error(err.detail || `Hiba: ${response.status}`)
    }

    uploadResult.value = await response.json()
    files.value = []

  } catch (err) {
    uploadError.value = err.message || 'Ismeretlen hiba történt.'
  } finally {
    isUploading.value = false
  }
}
</script>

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

      <!-- Drop Zone -->
      <div
        class="drop-zone"
        :class="{ 'drop-zone--active': isDragging, 'drop-zone--has-files': files.length > 0 }"
        @dragover.prevent="isDragging = true"
        @dragleave.prevent="isDragging = false"
        @drop.prevent="handleDrop"
        @click="fileInput.click()"
      >
        <input
          ref="fileInput"
          type="file"
          accept=".pdf"
          multiple
          hidden
          @change="handleFileInput"
        />
        <div class="drop-zone__placeholder">
          <span class="drop-icon">{{ files.length > 0 ? '📂' : '📄' }}</span>
          <p class="drop-title">{{ files.length > 0 ? 'Húzz ide további fájlokat' : 'Húzd ide a PDF fájlokat' }}</p>
          <p class="drop-sub">vagy kattints a tallózáshoz · max. 10 fájl</p>
        </div>
      </div>

      <!-- File List -->
      <transition-group name="list" tag="ul" class="file-list" v-if="files.length > 0">
        <li v-for="(file, index) in files" :key="file.name + index" class="file-item">
          <span class="file-icon">📄</span>
          <div class="file-info">
            <span class="file-name">{{ file.name }}</span>
            <span class="file-size">{{ formatSize(file.size) }}</span>
          </div>
          <button class="file-remove" @click.stop="removeFile(index)">✕</button>
        </li>
      </transition-group>

      <!-- Actions -->
      <div v-if="files.length > 0" class="upload-actions">
        <button class="btn-clear" :disabled="isUploading" @click="files = []">
          Összes törlése
        </button>
        <button class="btn-upload" :disabled="isUploading" @click="handleUpload">
          <span v-if="isUploading" class="spinner"></span>
          {{ isUploading ? 'Feltöltés...' : `Elemzés (${files.length} fájl)` }}
        </button>
      </div>

      <!-- Error -->
      <div v-if="uploadError" class="result-box result-box--error">
        <p class="result-title">⚠ Hiba történt</p>
        <p class="result-msg">{{ uploadError }}</p>
      </div>

      <!-- Result -->
      <div v-if="uploadResult" class="result-box result-box--success">
        <p class="result-title">✓ Elemzés kész</p>
        <p class="result-meta">Job ID: <code>{{ uploadResult.job_id }}</code></p>
        <div class="result-links">
          <a :href="uploadResult.downloads.extracted" class="result-link" download>
            📥 Extracted JSON
          </a>
          <a :href="uploadResult.downloads.normalized" class="result-link" download>
            📥 Normalized JSON
          </a>
          <a :href="uploadResult.downloads.priced" class="result-link" download>
            📥 Priced JSON
          </a>
        </div>
      </div>
    </main>
  </div>
</template>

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
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 24px;
  padding: 40px 24px;
  max-width: 640px;
  margin: 0 auto;
  width: 100%;
}

.welcome-card {
  text-align: center;
  padding: 36px 48px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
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

.drop-zone {
  width: 100%;
  border: 2px dashed var(--border);
  border-radius: var(--radius);
  padding: 40px 24px;
  text-align: center;
  cursor: pointer;
  transition: border-color 0.2s ease, background 0.2s ease;
  background: var(--surface);
}

.drop-zone:hover,
.drop-zone--active {
  border-color: var(--accent);
  background: rgba(124, 107, 175, 0.05);
}

.drop-zone--active {
  border-style: solid;
}

.drop-zone__placeholder { pointer-events: none; }

.drop-icon { font-size: 2rem; }

.drop-title {
  margin-top: 12px;
  font-size: 15px;
  color: var(--text);
}

.drop-sub {
  margin-top: 4px;
  font-size: 13px;
  color: var(--text-muted);
}

.file-list {
  list-style: none;
  padding: 0;
  margin: 0;
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.file-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  transition: border-color 0.2s ease;
}

.file-item:hover { border-color: var(--accent); }

.file-icon { font-size: 1.25rem; flex-shrink: 0; }

.file-info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.file-name {
  font-size: 14px;
  color: var(--text);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.file-size { font-size: 12px; color: var(--text-muted); }

.file-remove {
  background: transparent;
  border: none;
  color: var(--text-muted);
  cursor: pointer;
  font-size: 14px;
  padding: 4px 8px;
  border-radius: 4px;
  transition: color 0.2s ease, background 0.2s ease;
  flex-shrink: 0;
}

.file-remove:hover {
  color: #e06c6c;
  background: rgba(224, 108, 108, 0.1);
}

.upload-actions {
  display: flex;
  gap: 12px;
  width: 100%;
  justify-content: flex-end;
}

.btn-clear {
  padding: 9px 18px;
  background: transparent;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  color: var(--text-muted);
  font-family: 'DM Sans', sans-serif;
  font-size: 14px;
  cursor: pointer;
  transition: border-color 0.2s, color 0.2s;
}

.btn-clear:hover:not(:disabled) {
  border-color: #e06c6c;
  color: #e06c6c;
}

.btn-upload {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 9px 22px;
  background: var(--accent);
  border: 1px solid var(--accent);
  border-radius: var(--radius-sm);
  color: white;
  font-family: 'DM Sans', sans-serif;
  font-size: 14px;
  cursor: pointer;
  transition: opacity 0.2s;
}

.btn-upload:hover:not(:disabled) { opacity: 0.85; }
.btn-upload:disabled { opacity: 0.5; cursor: not-allowed; }
.btn-clear:disabled { opacity: 0.5; cursor: not-allowed; }

/* Result boxes */
.result-box {
  width: 100%;
  padding: 20px 24px;
  border-radius: var(--radius);
  border: 1px solid var(--border);
  background: var(--surface);
}

.result-box--error { border-color: #e06c6c; }
.result-box--success { border-color: #6cb578; }

.result-title {
  font-size: 15px;
  font-weight: 600;
  margin-bottom: 8px;
}

.result-box--error .result-title { color: #e06c6c; }
.result-box--success .result-title { color: #6cb578; }

.result-msg { font-size: 14px; color: var(--text-muted); }

.result-meta {
  font-size: 13px;
  color: var(--text-muted);
  margin-bottom: 12px;
}

.result-meta code {
  background: rgba(255,255,255,0.06);
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 12px;
}

.result-links {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.result-link {
  font-size: 13px;
  color: var(--accent);
  text-decoration: none;
  padding: 6px 12px;
  border: 1px solid var(--accent);
  border-radius: var(--radius-sm);
  transition: background 0.2s;
}

.result-link:hover {
  background: rgba(124, 107, 175, 0.1);
}

/* Transitions */
.list-enter-active,
.list-leave-active {
  transition: opacity 0.2s ease, transform 0.2s ease;
}

.list-enter-from { opacity: 0; transform: translateY(-8px); }
.list-leave-to { opacity: 0; transform: translateX(16px); }

.spinner {
  display: inline-block;
  width: 12px;
  height: 12px;
  border: 2px solid rgba(255,255,255,0.3);
  border-top-color: white;
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
}

@keyframes spin { to { transform: rotate(360deg); } }
</style>