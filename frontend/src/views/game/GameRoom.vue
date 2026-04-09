<template>
  <div class="game-room-fullscreen">
    <!-- 安全确认 Overlay -->
    <SecurityConfirmOverlay
      :game-type="gameType"
      :visible="showSecurityConfirm"
      @confirm="handleSecurityConfirm"
      @cancel="handleSecurityCancel"
    />

    <!-- 游戏视口区 -->
    <div class="game-viewport">
      <!-- VisualizerLoader -->
      <VisualizerLoader
        v-if="showVisualizer && gameType && gameId"
        :game-type="gameType"
        :game-id="gameId"
        :mode="isWatchMode ? 'viewer' : 'player'"
        @connection-change="handleConnectionChange"
        @state-update="handleStateUpdate"
        @game-event="handleGameEvent"
      />

      <!-- 展开面板按钮 -->
      <OpenPanelButton
        v-if="!isPanelOpen && !showSecurityConfirm"
        @click="openPanel"
      />
    </div>

    <!-- 侧边面板 -->
    <Transition name="slide-right">
      <SidePanel
        v-if="isPanelOpen"
        :game="game"
        :mode="isWatchMode ? 'viewer' : 'player'"
        :is-host="isHost"
        :current-user-id="currentUserId"
        :is-open="isPanelOpen"
        @close="closePanel"
        @refresh="handleRefresh"
        @start-game="handleStartGame"
        @leave-game="handleLeaveGame"
      />
    </Transition>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useGameStateStore } from '@/stores/gameState'
import { useAuthStore } from '@/stores/auth'
import { gamesApi } from '@/api'
import type { Game } from '@/types'
import type { GameClientStatus } from '@/composables/useGameClientCore'
import VisualizerLoader from '@/components/game/VisualizerLoader.vue'
import SecurityConfirmOverlay from '@/components/SecurityConfirmOverlay.vue'
import SidePanel from '@/components/SidePanel.vue'
import OpenPanelButton from '@/components/OpenPanelButton.vue'

const route = useRoute()
const router = useRouter()
const gameStateStore = useGameStateStore()
const authStore = useAuthStore()

// 游戏 ID
const gameId = computed(() => route.params.id as string)

// 模式：参与游戏或观战
const mode = computed(() => (route.meta.mode as string) || 'play')
const isWatchMode = computed(() => mode.value === 'watch')

// 状态
const game = ref<Game | null>(null)
const loading = ref(false)
const error = ref<string | null>(null)

// 安全确认
const showSecurityConfirm = ref(true)
const showVisualizer = ref(false)

// 侧边面板
const isPanelOpen = ref(false)

// 连接状态
const connectionStatus = ref<GameClientStatus>('idle')

// 计算属性
const gameType = computed(() => game.value?.game_type || '')
const currentUserId = computed(() => authStore.user?.user_id || '')
const isHost = computed(() => game.value?.host_user_id === currentUserId.value)

// 事件处理函数

/**
 * 处理安全确认 - 用户确认加载 Visualizer
 */
function handleSecurityConfirm() {
  showSecurityConfirm.value = false
  showVisualizer.value = true
}

/**
 * 处理安全取消 - 用户选择返回大厅
 */
function handleSecurityCancel() {
  gameStateStore.reset()
  router.push('/')
}

/**
 * 处理连接状态变化
 */
function handleConnectionChange(status: GameClientStatus) {
  connectionStatus.value = status
  if (status === 'error') {
    ElMessage.warning('连接已断开')
  }
}

/**
 * 处理游戏状态更新
 */
function handleStateUpdate(state: any) {
  console.log('[GameRoom] State updated:', state)
}

/**
 * 处理游戏事件
 */
function handleGameEvent(eventType: string, data: any) {
  console.log('[GameRoom] Game event:', eventType, data)
}

/**
 * 打开侧边面板
 */
function openPanel() {
  isPanelOpen.value = true
  // 面板展开时刷新数据
  fetchGameInfo()
}

/**
 * 关闭侧边面板
 */
function closePanel() {
  isPanelOpen.value = false
}

/**
 * 获取游戏信息
 */
async function fetchGameInfo() {
  try {
    loading.value = true
    error.value = null

    const gameData = (await gamesApi.getGame(gameId.value)).data

    if (gameData) {
      game.value = gameData
    } else {
      error.value = '游戏不存在'
    }
  } catch (err: any) {
    error.value = err.response?.data?.error || '获取游戏信息失败'
    console.error('获取游戏信息失败:', err)
  } finally {
    loading.value = false
  }
}

/**
 * 刷新数据
 */
async function handleRefresh() {
  await fetchGameInfo()
  ElMessage.success('数据已刷新')
}

/**
 * 开始游戏
 */
async function handleStartGame() {
  try {
    await ElMessageBox.confirm('确定要开始游戏吗？', '确认', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    await gamesApi.startGame(gameId.value)
    ElMessage.success('游戏已开始')
    
    // 刷新游戏信息
    await fetchGameInfo()
  } catch (err: any) {
    if (err !== 'cancel') {
      ElMessage.error(err.response?.data?.error || '开始游戏失败')
    }
  }
}

/**
 * 离开游戏
 */
async function handleLeaveGame() {
  try {
    await ElMessageBox.confirm('确定要离开游戏吗？', '确认', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    // 重置游戏状态
    gameStateStore.reset()

    // 返回大厅
    router.push('/')
  } catch (err: any) {
    if (err !== 'cancel') {
      console.error('离开游戏失败:', err)
    }
  }
}

// 组件挂载
onMounted(async () => {
  // 初始加载时不获取游戏信息，等待用户确认安全后再加载
  // 但可以先获取基本信息用于显示
  await fetchGameInfo()
})
</script>

<style scoped lang="scss">
.game-room-fullscreen {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  width: 100vw;
  height: 100vh;
  overflow: hidden;
  background: #f5f7fa;
}

.game-viewport {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  width: 100%;
  height: 100%;
}

// 侧边面板展开动画
.slide-right-enter-active,
.slide-right-leave-active {
  transition: all 0.3s ease-in-out;
}

.slide-right-enter-from {
  transform: translateX(100%);
  opacity: 0;
}

.slide-right-enter-to {
  transform: translateX(0);
  opacity: 1;
}

.slide-right-leave-from {
  transform: translateX(0);
  opacity: 1;
}

.slide-right-leave-to {
  transform: translateX(100%);
  opacity: 0;
}
</style>
