<template>
  <div class="chat-panel">
    <div class="chat-header">
      <span>📋 事件记录</span>
    </div>
    <div class="chat-messages" ref="msgContainer">
      <div v-if="messages.length === 0" class="chat-empty">暂无事件</div>
      <template v-for="(m, idx) in messages" :key="idx">
        <div v-if="m.type === 'round'" class="chat-card-round">{{ m.text }}</div>
        <div v-else-if="m.type === 'item'" class="chat-card-item">{{ m.text }}</div>
        <div v-else-if="m.type === 'shot'" class="chat-card-shot">{{ m.text }}</div>
        <div v-else class="chat-msg" :class="{ 'is-me': m.senderId === playerId }">
          <span class="msg-sender">{{ m.senderName }}</span>
          <span class="msg-text">{{ m.text }}</span>
        </div>
      </template>
    </div>
    <div class="chat-input" v-if="mode === 'player'">
      <input
        v-model="inputText"
        type="text"
        placeholder="输入消息..."
        maxlength="500"
        @keyup.enter="send"
      />
      <button @click="send" :disabled="!inputText.trim()">发送</button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, nextTick } from 'vue'
import type { ChatMessage } from '../types'

const props = defineProps<{
  messages: ChatMessage[]
  playerId: string | null
  mode: 'player' | 'viewer'
}>()

const emit = defineEmits<{
  'send-message': [text: string]
}>()

const inputText = ref('')
const msgContainer = ref<HTMLElement | null>(null)

watch(() => props.messages.length, () => {
  nextTick(() => {
    if (msgContainer.value) {
      msgContainer.value.scrollTop = msgContainer.value.scrollHeight
    }
  })
})

function send() {
  const text = inputText.value.trim()
  if (!text) return
  emit('send-message', text)
  inputText.value = ''
}
</script>

<style scoped>
.chat-panel {
  display: flex;
  flex-direction: column;
  background: rgba(255, 255, 255, 0.04);
  border-left: 1px solid rgba(255, 255, 255, 0.06);
}

.chat-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 12px;
  font-size: 0.9em;
  font-weight: 600;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
  flex-shrink: 0;
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 8px 10px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.chat-empty {
  color: #555;
  text-align: center;
  margin-top: 24px;
  font-size: 0.85em;
}

.chat-msg {
  padding: 3px 0;
  font-size: 0.85em;
  line-height: 1.4;
}

.chat-msg.is-me .msg-sender {
  color: #3b82f6;
}

.msg-sender {
  color: #888;
  font-weight: 600;
  margin-right: 4px;
}

.msg-sender::after {
  content: ':';
}

.msg-text {
  color: #ddd;
  word-break: break-word;
}

/* ---- 事件卡片 ---- */
.chat-card-round {
  text-align: center;
  background: rgba(59, 130, 246, 0.08);
  border-radius: 8px;
  padding: 4px 10px;
  margin: 2px 0;
  font-size: 0.75em;
  color: #93c5fd;
}

.chat-card-item {
  background: rgba(255, 255, 255, 0.02);
  border-left: 2px solid #a78bfa;
  border-radius: 0 4px 4px 0;
  padding: 2px 8px;
  margin: 1px 0;
  font-size: 0.78em;
  color: #ccc;
}

.chat-card-shot {
  background: rgba(255, 255, 255, 0.02);
  border-left: 2px solid #f87171;
  border-radius: 0 4px 4px 0;
  padding: 2px 8px;
  margin: 1px 0;
  font-size: 0.78em;
  color: #ccc;
}

.chat-input {
  display: flex;
  gap: 6px;
  padding: 8px 10px;
  border-top: 1px solid rgba(255, 255, 255, 0.06);
  flex-shrink: 0;
}

.chat-input input {
  flex: 1;
  padding: 6px 10px;
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 6px;
  background: rgba(255, 255, 255, 0.06);
  color: #e0e0e0;
  font-size: 0.85em;
  outline: none;
}

.chat-input input:focus {
  border-color: #3b82f6;
}

.chat-input button {
  padding: 6px 14px;
  border: none;
  border-radius: 6px;
  background: #3b82f6;
  color: white;
  font-size: 0.85em;
  cursor: pointer;
}

.chat-input button:hover:not(:disabled) {
  background: #2563eb;
}

.chat-input button:disabled {
  opacity: 0.4;
  cursor: default;
}
</style>
