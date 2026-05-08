<template>
  <div class="buckshot-viz" :class="{ 'viewer-mode': mode === 'viewer' }">
    <div class="main-content">
    <!-- 等待状态 -->
    <div v-if="!gameState || gameState.status === 'waiting'" class="waiting">
      <div class="waiting-icon">⏳</div>
      <p>等待游戏开始...</p>
      <div v-if="gameState?.players?.length" class="joined-players">
        <div v-for="p in gameState.players" :key="p.id" class="joined-player">
          <span class="role-icon">{{ p.role === 'dealer' ? '🎩' : '🎭' }}</span>
          <span class="pl-name">{{ p.nickname || p.role }}</span>
          <span class="ready-badge">已加入</span>
        </div>
      </div>
      <p class="sub">等待对手加入... ({{ gameState?.players?.length || 0 }}/2)</p>
    </div>

    <!-- 游戏结束覆盖 -->
    <div v-else-if="gameState.status === 'finished'" class="game-over">
      <div class="over-icon">{{ winnerIcon }}</div>
      <h2>{{ winnerText }}</h2>
      <p>{{ gameState.game_over_reason }}</p>
    </div>

    <!-- 游戏中 -->
    <template v-else>
      <!-- 头部 -->
      <div class="game-header">
        <h1>🪚 恶魔轮盘</h1>
        <p v-if="gameState.round" class="round-info">
          第 {{ gameState.round.round_number }} 轮 · 第 {{ gameState.round.sub_round_number }} 子轮次
        </p>
      </div>

      <!-- 双方玩家面板 -->
      <div class="players-row">
        <PlayerPanel
          v-for="p in gameState.players"
          :key="p.id"
          :player="p"
          :is-you="p.id === playerId"
          :items-hidden="isItemsHidden"
        />
      </div>

      <!-- 弹膛 -->
      <ChamberBar :chamber="gameState.chamber" />

      <!-- 弹药选择器 -->
      <ShellPicker
        v-if="showShellPicker"
        :state="gameState"
        :player-id="playerId"
        @submit="handleSelectShells"
      />

      <!-- 弹药选择等待（phase=shell_selection，但当前玩家不是选择人） -->
      <div v-else-if="isWaitingForShellSelection" class="waiting-turn">
        ⏳ {{ shellSelectionWaitMessage }}
      </div>

      <!-- 操作区（仅玩家模式 + playing阶段 + 轮到本人） -->
      <template v-else-if="mode === 'player' && gameState.current_turn === playerId && gameState.phase === 'playing'">
        <ItemBar
          :items="myItems"
          @use-item="handleUseItem"
        />
        <TurnHistory :actions="turnActions" />
        <div class="shoot-controls">
          <button class="btn-shoot-self" @click="handleShoot('self')">
            🔫 射击自己
          </button>
          <button class="btn-shoot-opp" @click="handleShoot('opponent')">
            🎯 射击对手
          </button>
        </div>
      </template>

      <!-- 等待对手提示（playing阶段但不是本人回合） -->
      <div v-if="mode === 'player' && gameState.current_turn !== playerId && gameState.phase === 'playing'" class="waiting-turn">
        等待对手行动...
      </div>
    </template>
    </div><!-- .main-content -->

    <ChatPanel
      :messages="chatMessages"
      :player-id="playerId"
      :mode="mode"
      @send-message="handleSendChat"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, nextTick, onMounted, onUnmounted } from 'vue'
import type { GameState, TurnAction, ChatMessage } from './types'
import { ITEM_EMOJI, ITEM_NAMES } from './types'
import PlayerPanel from './components/PlayerPanel.vue'
import ChamberBar from './components/ChamberBar.vue'
import ShellPicker from './components/ShellPicker.vue'
import ItemBar from './components/ItemBar.vue'
import TurnHistory from './components/TurnHistory.vue'
import ChatPanel from './components/ChatPanel.vue'

const props = defineProps<{
  instanceId: number
  gameType: string
  mode: 'player' | 'viewer'
  playerId: string | null
  getState: () => { state: any; version: number }
  sendGameEvent: (eventType: string, data: any) => Promise<void>
}>()

const gameState = ref<GameState | null>(null)

const isItemsHidden = computed(() => {
  const ss = gameState.value?.shell_selection
  return ss ? ss.phase !== 'done' : false
})

const showShellPicker = computed(() => {
  if (!gameState.value || props.mode !== 'player') return false
  const ss = gameState.value.shell_selection
  const myId = props.playerId
  if (!myId || !ss || ss.phase === 'done' || ss.phase === 'waiting') return false
  if (ss.phase === 'first_selecting' && ss.first_selector !== myId) return false
  if (ss.phase === 'second_selecting' && ss.second_selector !== myId) return false
  return true
})

const isWaitingForShellSelection = computed(() => {
  if (!gameState.value || gameState.value.phase !== 'shell_selection') return false
  const ss = gameState.value.shell_selection
  const myId = props.playerId
  if (!myId || !ss || ss.phase === 'done' || ss.phase === 'waiting') return false
  if (ss.phase === 'first_selecting' && ss.first_selector === myId) return false
  if (ss.phase === 'second_selecting' && ss.second_selector === myId) return false
  return true
})

const shellSelectionWaitMessage = computed(() => {
  const ss = gameState.value?.shell_selection
  if (!ss) return ''
  if (ss.phase === 'first_selecting') return `${getPlayerName(ss.first_selector)} 正在选择弹药...`
  if (ss.phase === 'second_selecting') return `${getPlayerName(ss.second_selector)} 正在选择弹药...`
  return '弹药选择进行中...'
})

function getPlayerName(pid: string): string {
  return gameState.value?.players.find(p => p.id === pid)?.nickname || pid
}

const myPlayer = computed(() => {
  return gameState.value?.players.find(p => p.id === props.playerId) || null
})

const myItems = computed(() => {
  return myPlayer.value?.items || []
})

const winnerIcon = computed(() => {
  if (gameState.value?.winner === props.playerId) return '🎉'
  return '💀'
})

const winnerText = computed(() => {
  if (gameState.value?.winner === props.playerId) return '你赢了！'
  if (gameState.value?.winner) return '你输了'
  return '游戏结束'
})

const turnActions = ref<TurnAction[]>([])

watch(() => gameState.value?.current_turn, () => {
  nextTick(() => { turnActions.value = [] })
})

const chatMessages = ref<ChatMessage[]>([])

const handleSendChat = async (text: string) => {
  await props.sendGameEvent('chat_message', { text })
}

// 弹药选择
const handleSelectShells = async (data: { live: number; blank: number }) => {
  await props.sendGameEvent('select_shells', data)
}

// 使用道具
const handleUseItem = async (item: string) => {
  await props.sendGameEvent('use_item', { item })
}

// 射击
const handleShoot = async (target: 'self' | 'opponent') => {
  await props.sendGameEvent('shoot', { target })
}

// 状态/事件桥接
const onStateUpdate = (e: Event) => {
  const detail = (e as CustomEvent).detail
  gameState.value = detail.state as GameState
}

const onGameEvent = (e: Event) => {
  const { eventType, data } = (e as CustomEvent).detail
  if (eventType === 'item_used') {
    const actorId = data.player_id
    if (actorId === gameState.value?.current_turn) {
      turnActions.value.push({
        type: 'item_used',
        playerId: data.player_id,
        item: data.item,
        itemName: ITEM_NAMES[data.item] || data.item,
        itemEmoji: ITEM_EMOJI[data.item] || '❓',
        effectMessage: data.effect?.message || '',
      })
    }
    const pName = gameState.value?.players.find(p => p.id === data.player_id)?.nickname || data.player_id
    chatMessages.value.push({
      senderId: data.player_id,
      senderName: pName,
      text: `${pName}: ${ITEM_EMOJI[data.item] || '❓'}${ITEM_NAMES[data.item] || data.item} → ${data.effect?.message || ''}`,
      timestamp: 0,
      type: 'item',
    })
  } else if (eventType === 'shot_result') {
    const actorId = data.shooter_id
    if (actorId === gameState.value?.current_turn) {
      turnActions.value.push({
        type: 'shot',
        playerId: data.shooter_id,
        target: data.target,
        shellType: data.shell_type,
        damage: data.damage,
      })
    }
    const pName = gameState.value?.players.find(p => p.id === data.shooter_id)?.nickname || data.shooter_id
    const shellEmoji = data.shell_type === 'live' ? '🔴' : '⚪️'
    const shellName = data.shell_type === 'live' ? '实弹' : '空包弹'
    chatMessages.value.push({
      senderId: data.shooter_id,
      senderName: pName,
      text: `${pName}: 🔫 射击${data.target === 'self' ? '自己' : '对手'} → ${shellEmoji}${shellName}${data.damage ? ` (${data.damage}伤)` : ''}`,
      timestamp: 0,
      type: 'shot',
    })
  } else if (eventType === 'sub_round_started') {
    chatMessages.value.push({
      senderId: '',
      senderName: '',
      text: `第${data.round_number}轮 · 第${data.sub_round_number}子轮次  |  弹药 ${data.total_shells} 发`,
      timestamp: 0,
      type: 'round',
    })
  } else if (eventType === 'chat_broadcast') {
    chatMessages.value.push({
      senderId: data.sender_id,
      senderName: data.sender_name,
      text: data.text,
      timestamp: data.timestamp,
    })
  } else if (eventType === 'llm_output') {
    chatMessages.value.push({
      senderId: data.sender_id,
      senderName: '💭 ' + data.sender_name,
      text: data.reasoning + (data.action ? ' → ' + data.action : ''),
      timestamp: data.timestamp,
    })
  }
}

onMounted(() => {
  const initial = props.getState()
  gameState.value = initial?.state as GameState || null

  window.addEventListener(`game-state-update-${props.instanceId}`, onStateUpdate)
  window.addEventListener(`game-event-${props.instanceId}`, onGameEvent)
})

onUnmounted(() => {
  window.removeEventListener(`game-state-update-${props.instanceId}`, onStateUpdate)
  window.removeEventListener(`game-event-${props.instanceId}`, onGameEvent)
})
</script>

<style scoped>
.buckshot-viz {
  display: flex;
  position: relative;
  padding: 0;
  font-family: system-ui, -apple-system, sans-serif;
  background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
  color: #e0e0e0;
  height: 100%;
  border-radius: 12px;
  overflow: hidden;
}

.main-content {
  flex: 1;
  padding: 16px;
  overflow-y: auto;
  min-width: 0;
}

/* Chat sidebar - rendered as direct child of buckshot-viz */
.chat-panel {
  width: 360px;
  flex-shrink: 0;
}

.waiting, .game-over, .waiting-turn {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 48px 16px;
  text-align: center;
}

.waiting-icon, .over-icon {
  font-size: 3em;
  margin-bottom: 12px;
}

.joined-players {
  margin: 12px 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.joined-player {
  display: flex;
  align-items: center;
  gap: 8px;
  background: rgba(255, 255, 255, 0.08);
  padding: 8px 16px;
  border-radius: 8px;
  min-width: 200px;
}

.pl-name {
  font-weight: 600;
  flex: 1;
  text-align: left;
}

.ready-badge {
  background: #22c55e;
  color: #1a1a2e;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 0.75em;
  font-weight: 600;
}

.game-header {
  text-align: center;
  margin-bottom: 16px;
}

.game-header h1 {
  font-size: 1.4em;
  margin: 0 0 4px;
}

.round-info {
  font-size: 0.9em;
  color: #888;
  margin: 0;
}

.players-row {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
}

.shoot-controls {
  display: flex;
  gap: 8px;
  margin-top: 12px;
}

.btn-shoot-self {
  flex: 1;
  padding: 12px;
  border: none;
  border-radius: 8px;
  background: #2563eb;
  color: white;
  font-size: 1em;
  font-weight: bold;
  cursor: pointer;
  transition: transform 0.1s;
}

.btn-shoot-self:hover {
  background: #1d4ed8;
  transform: scale(1.02);
}

.btn-shoot-opp {
  flex: 1;
  padding: 12px;
  border: none;
  border-radius: 8px;
  background: #dc2626;
  color: white;
  font-size: 1em;
  font-weight: bold;
  cursor: pointer;
  transition: transform 0.1s;
}

.btn-shoot-opp:hover {
  background: #b91c1c;
  transform: scale(1.02);
}

.waiting-turn {
  color: #666;
  font-size: 0.95em;
  margin-top: 24px;
}
</style>
