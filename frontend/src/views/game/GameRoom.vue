<template>
  <div class="game-room-fullscreen">
    <!-- 错误详情对话框 -->
    <el-dialog
      v-model="errorDialogVisible"
      :title="errorDialogTitle"
      width="600px"
      class="error-detail-dialog"
      :close-on-click-modal="false"
    >
      <div class="error-content">
        <div class="error-message-box">
          <el-icon class="error-icon"><CircleCloseFilled /></el-icon>
          <span class="error-text">{{ errorDialogMessage }}</span>
        </div>
        <div class="error-details-section">
          <div class="section-title">响应详情</div>
          <div class="code-block">
            <pre>{{ errorDialogDetails }}</pre>
          </div>
        </div>
      </div>
      <template #footer>
        <el-button type="primary" @click="errorDialogVisible = false">
          确定
        </el-button>
      </template>
    </el-dialog>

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
import { CircleCloseFilled } from '@element-plus/icons-vue'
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

// 错误对话框状态
const errorDialogVisible = ref(false)
const errorDialogTitle = ref('')
const errorDialogMessage = ref('')
const errorDialogDetails = ref('')

// 计算属性
const gameType = computed(() => game.value?.game_type || '')
const currentUserId = computed(() => authStore.user?.user_id || '')
const isHost = computed(() => game.value?.host_user_id === currentUserId.value)

/**
 * 显示错误详情对话框
 */
function showErrorDialog(title: string, message: string, details: any) {
  errorDialogTitle.value = title
  errorDialogMessage.value = message
  errorDialogDetails.value = typeof details === 'string' ? details : JSON.stringify(details, null, 2)
  errorDialogVisible.value = true
}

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
    const errorData = err.response?.data
    const errorMessage = errorData?.error || errorData?.detail?.message || '获取游戏信息失败'
    const errorDetails = JSON.stringify(errorData, null, 2)
    
    error.value = errorMessage
    showErrorDialog('获取游戏信息失败', errorMessage, errorDetails)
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
      const errorData = err.response?.data
      const errorMessage = errorData?.error || errorData?.detail?.message || '开始游戏失败'
      const errorDetails = JSON.stringify(errorData, null, 2)
      
      showErrorDialog('开始游戏失败', errorMessage, errorDetails)
      ElMessage.error(errorMessage)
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

// 错误详情对话框样式
.error-detail-dialog {
  :deep(.el-dialog__header) {
    margin-right: 0;
    padding: 20px 24px;
    border-bottom: 1px solid #e4e7ed;

    .el-dialog__title {
      font-weight: 600;
      color: #303133;
    }
  }

  :deep(.el-dialog__body) {
    padding: 24px;
  }

  :deep(.el-dialog__footer) {
    padding: 16px 24px;
    border-top: 1px solid #e4e7ed;
  }

  .error-content {
    .error-message-box {
      display: flex;
      align-items: center;
      padding: 16px;
      background: #fef0f0;
      border-radius: 8px;
      border-left: 4px solid #f56c6c;
      margin-bottom: 20px;

      .error-icon {
        font-size: 24px;
        color: #f56c6c;
        margin-right: 12px;
        flex-shrink: 0;
      }

      .error-text {
        font-size: 15px;
        color: #606266;
        font-weight: 500;
        line-height: 1.5;
      }
    }

    .error-details-section {
      .section-title {
        font-size: 13px;
        color: #909399;
        font-weight: 600;
        margin-bottom: 10px;
        text-transform: uppercase;
        letter-spacing: 0.5px;
      }

      .code-block {
        background: #f8f9fa;
        border: 1px solid #e4e7ed;
        border-radius: 8px;
        overflow: hidden;

        pre {
          margin: 0;
          padding: 16px;
          font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
          font-size: 13px;
          line-height: 1.6;
          color: #606266;
          max-height: 400px;
          overflow: auto;
          white-space: pre-wrap;
          word-wrap: break-word;
        }
      }
    }
  }
}

@media (max-width: 768px) {
  .error-detail-dialog {
    width: 90% !important;

    .error-content {
      .code-block pre {
        max-height: 300px;
      }
    }
  }
}
</style>
