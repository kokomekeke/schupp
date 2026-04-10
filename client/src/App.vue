<template>
  <NavBar></NavBar>
  <RouterView v-slot="{ Component }">
    <Transition name="fade" mode="out-in">
      <component :is="Component" />
    </Transition>
  </RouterView>
</template>

<script setup>
import { RouterView } from 'vue-router'
import { onMounted } from 'vue'
import { useAuthStore } from './stores/auth'
import NavBar from "@/components/NavBar.vue";

const auth = useAuthStore()

onMounted(async () => {
  await auth.fetchMe()
})
</script>