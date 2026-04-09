<template>
  <el-button class="open-panel-button" circle @click="handleClick">
    <el-icon :size="20"><ArrowLeft /></el-icon>
  </el-button>
</template>

<script setup lang="ts">
import { ArrowLeft } from '@element-plus/icons-vue'

const emit = defineEmits<{
  click: []
}>()

function handleClick() {
  emit('click')
}
</script>

<style scoped lang="scss">
.open-panel-button {
  position: fixed;
  right: 20px;
  top: 50%;
  transform: translateY(-50%);
  width: 48px;
  height: 48px;
  background: rgba(255, 255, 255, 0.9);
  backdrop-filter: blur(10px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  border: 1px solid #e4e7ed;
  transition: all 0.2s ease;
  z-index: 999;
  display: flex;
  align-items: center;
  justify-content: center;

  &:hover {
    transform: translateY(-50%) scale(1.1);
    box-shadow: 0 6px 16px rgba(0, 0, 0, 0.2);
    background: rgba(255, 255, 255, 1);
  }

  &:active {
    transform: translateY(-50%) scale(0.95);
  }

  .el-icon {
    transition: transform 0.2s;
  }

  &:hover .el-icon {
    transform: translateX(-2px);
  }
}
</style>
