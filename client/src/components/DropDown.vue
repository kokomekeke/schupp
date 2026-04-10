<script setup>
import { ref, onMounted, onBeforeUnmount } from 'vue'

const props = defineProps({
  items: { type: Array, default: () => [] }
})

const emit = defineEmits(['select'])
const isOpen = ref(false)
const dropdownRef = ref(null)

function toggle() {
  isOpen.value = !isOpen.value
}

function close() {
  isOpen.value = false
}

function select(item) {
  emit('select', item)
  close()
}

// ✅ Kívülre kattintás figyelése – natív módon
function handleClickOutside(event) {
  if (dropdownRef.value && !dropdownRef.value.contains(event.target)) {
    close()
  }
}

onMounted(() => document.addEventListener('click', handleClickOutside))
onBeforeUnmount(() => document.removeEventListener('click', handleClickOutside))
</script>

<template>
  <div class="dropdown" ref="dropdownRef">
    <div @click.stop="toggle">
      <slot name="trigger">
        <button class="default-btn">Field</button>
      </slot>
    </div>

    <transition name="fade">
      <div v-if="isOpen" class="dropdown-menu">
        <slot name="items" :items="items">
          <div
            v-for="(item, index) in items"
            :key="index"
            class="dropdown-item"
            @click="select(item)"
          >
            {{ item.label }}
          </div>
        </slot>
      </div>
    </transition>
  </div>
</template>

<style scoped>
.dropdown {
  position: relative;
  display: inline-block;
}

.default-btn {
  background: transparent;
  border: none;
  color: white;
  font-size: 1rem;
  cursor: pointer;
  padding: 0.5rem 1rem;
  border-radius: 4px;
  transition: background 0.2s ease;
  display: flex;
  align-items: center;
  gap: 0.4rem;
}

.default-btn::after {
  content: '▾';
  font-size: 0.75rem;
  transition: transform 0.2s ease;
}

.default-btn.open::after {
  transform: rotate(180deg);
}

.default-btn:hover {
  background: #555;
}

.dropdown-menu {
  position: absolute;
  background: #1e1e1e;
  border-radius: 8px;
  padding: 8px;
  min-width: 150px;
  z-index: 1000;
  top: calc(100% + 4px);
  left: 0;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.4);
  border: 1px solid #444;
}

.dropdown-item {
  padding: 8px 12px;
  cursor: pointer;
  color: white;
  border-radius: 4px;
  transition: background 0.15s ease;
}

.dropdown-item:hover {
  background: #333;
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.15s ease, transform 0.15s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
  transform: translateY(-6px);
}
</style>