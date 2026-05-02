<template>
  <Teleport to="body">
    <Transition name="dialog-fade">
      <div v-if="visible" class="confirm-dialog-overlay" @click="onCancel">
        <div class="confirm-dialog" @click.stop>
          <div class="dialog-header">
            <span class="dialog-title">{{ title }}</span>
          </div>
          <div class="dialog-content">
            <p>{{ message }}</p>
          </div>
          <div class="dialog-footer">
            <button class="btn btn-cancel" @click="onCancel">取消</button>
            <button class="btn btn-confirm" @click="onConfirm">确认</button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup lang="ts">
defineProps<{
  visible: boolean;
  title?: string;
  message?: string;
}>();

const emit = defineEmits<{
  confirm: [];
  cancel: [];
}>();

function onConfirm() {
  emit('confirm');
}

function onCancel() {
  emit('cancel');
}
</script>

<style scoped>
.confirm-dialog-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-color: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.confirm-dialog {
  background-color: var(--color-bg-panel);
  border-radius: var(--radius-md);
  border: 1px solid var(--color-border-default);
  min-width: 320px;
  max-width: 90vw;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
}

.dialog-header {
  padding: var(--space-md);
  border-bottom: 1px solid var(--color-border-default);
}

.dialog-title {
  font-size: var(--font-size-md);
  font-weight: var(--font-weight-bold);
  color: var(--color-text-primary);
}

.dialog-content {
  padding: var(--space-lg) var(--space-md);
}

.dialog-content p {
  margin: 0;
  font-size: var(--font-size-sm);
  color: var(--color-text-secondary);
  line-height: 1.5;
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: var(--space-sm);
  padding: var(--space-md);
  border-top: 1px solid var(--color-border-default);
}

.btn {
  padding: var(--space-sm) var(--space-lg);
  border-radius: var(--radius-sm);
  font-size: var(--font-size-sm);
  cursor: pointer;
  transition: all var(--duration-fast);
  border: 1px solid transparent;
}

.btn-cancel {
  background-color: var(--color-bg-card);
  color: var(--color-text-secondary);
  border-color: var(--color-border-default);
}

.btn-cancel:hover {
  background-color: var(--color-bg-input);
  color: var(--color-text-primary);
}

.btn-confirm {
  background-color: var(--color-primary);
  color: var(--color-text-primary);
}

.btn-confirm:hover {
  background-color: var(--color-primary-hover);
}

.dialog-fade-enter-active,
.dialog-fade-leave-active {
  transition: opacity var(--duration-normal) var(--ease-default);
}

.dialog-fade-enter-from,
.dialog-fade-leave-to {
  opacity: 0;
}
</style>
