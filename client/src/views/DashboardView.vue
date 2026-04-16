<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()

const isDragging = ref(false)
const files = ref([])
const fileInput = ref(null)

function handleDrop(e) {
  isDragging.value = false
  addFiles(Array.from(e.dataTransfer.files))
}

function handleFileInput(e) {
  addFiles(Array.from(e.target.files))
  e.target.value = ''
}

function addFiles(newFiles) {
  const existing = new Set(files.value.map(f => f.name))
  files.value.push(...newFiles.filter(f => !existing.has(f.name)))
}

function removeFile(index) {
  files.value.splice(index, 1)
}

function formatSize(bytes) {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

function handleAnalyze() {
  if (!files.value.length) return
  router.push({
    name: 'Result',
    state: {
      files: files.value.map(f => f.name),
      jobId: 'demo-' + Math.random().toString(36).slice(2, 10),
    },
  })
}
</script>

<template>
  <div class="dashboard-page">
    <main class="dash-content">

      <div
        class="drop-zone"
        :class="{ 'drop-zone--active': isDragging, 'drop-zone--has-files': files.length > 0 }"
        @dragover.prevent="isDragging = true"
        @dragleave.prevent="isDragging = false"
        @drop.prevent="handleDrop"
        @click="fileInput.click()"
      >
        <input ref="fileInput" type="file" accept=".pdf" multiple hidden @change="handleFileInput" />
        <div class="drop-zone__placeholder">
          <span class="drop-icon">{{ files.length > 0 ? '📂' : '📄' }}</span>
          <p class="drop-title">{{ files.length > 0 ? 'Húzz ide további fájlokat' : 'Húzd ide a fájlokat' }}</p>
          <p class="drop-sub">vagy kattints a tallózáshoz · PDF, XLS, CSV</p>
        </div>
      </div>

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

      <div v-if="files.length > 0" class="upload-actions">
        <button class="btn-clear" @click="files = []">Összes törlése</button>
        <button class="btn-upload" @click="handleAnalyze">
          ✦ Elemzés indítása ({{ files.length }} fájl)
        </button>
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

.dash-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 24px;
  padding: 40px 24px;
  max-width: 680px;
  margin: 0 auto;
  width: 100%;
}

.drop-zone {
  width: 100%;
  border: 2px dashed var(--border);
  border-radius: var(--radius);
  padding: 60px 24px;
  text-align: center;
  cursor: pointer;
  transition: border-color 0.2s, background 0.2s;
  background: var(--surface);
}
.drop-zone:hover,
.drop-zone--active {
  border-color: var(--accent);
  background: rgba(200,169,110,0.04);
}
.drop-zone--active { border-style: solid; }
.drop-zone__placeholder { pointer-events: none; }
.drop-icon { font-size: 2.5rem; }
.drop-title { margin-top: 14px; font-size: 16px; color: var(--text); }
.drop-sub { margin-top: 5px; font-size: 13px; color: var(--text-muted); }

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
  transition: border-color 0.2s;
}
.file-item:hover { border-color: var(--accent); }
.file-icon { font-size: 1.25rem; flex-shrink: 0; }
.file-info { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px; }
.file-name { font-size: 14px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.file-size { font-size: 12px; color: var(--text-muted); }
.file-remove {
  background: transparent;
  border: none;
  color: var(--text-muted);
  cursor: pointer;
  font-size: 14px;
  padding: 4px 8px;
  border-radius: 4px;
  transition: color 0.2s, background 0.2s;
  flex-shrink: 0;
}
.file-remove:hover { color: var(--danger); background: rgba(224,108,108,0.1); }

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
.btn-clear:hover { border-color: var(--danger); color: var(--danger); }
.btn-upload {
  padding: 9px 24px;
  background: linear-gradient(135deg, var(--violet), var(--accent));
  border: none;
  border-radius: var(--radius-sm);
  color: white;
  font-family: 'DM Sans', sans-serif;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: opacity 0.2s;
}
.btn-upload:hover { opacity: 0.88; }

.list-enter-active, .list-leave-active { transition: opacity 0.2s, transform 0.2s; }
.list-enter-from { opacity: 0; transform: translateY(-8px); }
.list-leave-to { opacity: 0; transform: translateX(16px); }
</style>