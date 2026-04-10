<script setup lang="ts">

</script>

<template>



<template>
  <div class="upload-container">
    <div
      class="drop-zone"
      :class="{ 'is-dragging': isDragging }"
      @dragover.prevent="onDragOver"
      @dragleave="onDragLeave"
      @drop.prevent="onDrop"
      @click="triggerFileInput"
    >
      <p v-if="!isDragging">
        Húzd ide a fájlokat (PDF, képek, stb.) vagy kattints a feltöltéshez
      </p>
      <p v-else>
        Engedd el a fájlokat 👇
      </p>

      <input
        type="file"
        ref="fileInput"
        class="hidden-input"
        multiple
        @change="onFileChange"
      />
    </div>

    <div v-if="files.length" class="file-list">
      <h3>Feltöltött fájlok:</h3>
      <ul>
        <li v-for="(file, index) in files" :key="index">
          {{ file.name }} ({{ formatSize(file.size) }})
        </li>
      </ul>
    </div>
  </div>
</template>

<script setup>
import { ref } from "vue";

const isDragging = ref(false);
const files = ref([]);
const fileInput = ref(null);

const onDragOver = () => {
  isDragging.value = true;
};

const onDragLeave = () => {
  isDragging.value = false;
};

const onDrop = (event) => {
  isDragging.value = false;
  const droppedFiles = Array.from(event.dataTransfer.files);
  handleFiles(droppedFiles);
};

const onFileChange = (event) => {
  const selectedFiles = Array.from(event.target.files);
  handleFiles(selectedFiles);
};

const handleFiles = (newFiles) => {
  // Itt tudsz szűrni pl. csak PDF-re:
  // const filtered = newFiles.filter(f => f.type === "application/pdf");

  files.value.push(...newFiles);
};

const triggerFileInput = () => {
  fileInput.value.click();
};

const formatSize = (size) => {
  return (size / 1024 / 1024).toFixed(2) + " MB";
};
</script>

<style scoped>
.upload-container {
  max-width: 500px;
  margin: 20px auto;
  font-family: Arial, sans-serif;
}

.drop-zone {
  border: 2px dashed #aaa;
  border-radius: 12px;
  padding: 40px;
  text-align: center;
  cursor: pointer;
  transition: 0.2s;
}

.drop-zone.is-dragging {
  border-color: #42b883;
  background-color: #f0fdf4;
}

.hidden-input {
  display: none;
}

.file-list {
  margin-top: 20px;
}

.file-list ul {
  padding-left: 20px;
}
</style>


</template>

<style scoped>

</style>