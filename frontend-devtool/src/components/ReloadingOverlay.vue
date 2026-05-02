<template>
  <Teleport to="body">
    <Transition name="reloading-fade" @after-enter="onAfterEnter">
      <div v-if="visible" class="reloading-overlay">
        <div class="reloading-box">
          <div class="reloading-spinner"></div>
          <p class="reloading-text">{{ text }}</p>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup lang="ts">
defineProps<{
  visible: boolean;
  text?: string;
}>();

const emit = defineEmits<{
  afterEnter: [];
}>();

function onAfterEnter() {
  emit('afterEnter');
}
</script>

<style scoped>
.reloading-overlay {
  position: fixed;
  inset: 0;
  background-color: var(--color-bg-base);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
}

.reloading-box {
  text-align: center;
}

.reloading-spinner {
  width: 48px;
  height: 48px;
  border: 4px solid var(--color-border-default);
  border-top-color: var(--color-primary);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
  margin: 0 auto var(--space-md);
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.reloading-text {
  color: var(--color-text-primary);
  font-size: var(--font-size-lg);
}

.reloading-fade-enter-active,
.reloading-fade-leave-active {
  transition: opacity 0.3s ease;
}

.reloading-fade-enter-from,
.reloading-fade-leave-to {
  opacity: 0;
}
</style>
