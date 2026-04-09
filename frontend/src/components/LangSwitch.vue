<template>
  <div class="lang-switch">
    <el-dropdown @command="handleCommand">
      <span class="lang-current">
        {{ currentLangLabel }}
        <el-icon><arrow-down /></el-icon>
      </span>
      <template #dropdown>
        <el-dropdown-menu>
          <el-dropdown-item command="zh">中文</el-dropdown-item>
          <el-dropdown-item command="en">English</el-dropdown-item>
        </el-dropdown-menu>
      </template>
    </el-dropdown>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { ArrowDown } from '@element-plus/icons-vue'

const { locale } = useI18n()

const currentLangLabel = computed(() => {
  return locale.value === 'zh' ? '中文' : 'English'
})

const handleCommand = (command: string) => {
  locale.value = command
  localStorage.setItem('lang', command)
}
</script>

<style scoped lang="scss">
.lang-switch {
  .lang-current {
    cursor: pointer;
    color: var(--el-text-color-primary);
    display: flex;
    align-items: center;
    gap: 4px;
    
    &:hover {
      color: var(--el-color-primary);
    }
  }
}
</style>
