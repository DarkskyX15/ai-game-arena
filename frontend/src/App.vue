<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import MainLayout from '@/layouts/MainLayout.vue'

const route = useRoute()

// 不需要布局的页面（登录、注册、管理后台）
const noLayoutRoutes = ['/login', '/register']

const showLayout = computed(() => {
  // 登录/注册页面不使用布局
  if (noLayoutRoutes.includes(route.path)) return false
  // 管理后台使用自己的布局，不使用 MainLayout
  if (route.path.startsWith('/admin')) return false
  // 全屏模式（如游戏房间）不使用 MainLayout
  if (route.meta.fullscreen) return false
  return true
})
</script>

<template>
  <MainLayout v-if="showLayout">
    <router-view />
  </MainLayout>
  <router-view v-else />
</template>

<style scoped></style>
