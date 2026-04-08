<template>
  <div class="game-room-page">
    <!-- 连接状态 -->
    <div v-if="connectionStatus !== 'connected'" class="connection-status">
      <el-alert
        :title="connectionStatusText"
        :type="connectionAlertType"
        :closable="false"
        show-icon
      />
    </div>

    <!-- 加载中 -->
    <div v-if="loading" class="loading-container">
      <el-skeleton :rows="10" animated />
    </div>

    <!-- 错误 -->
    <div v-else-if="error" class="error-container">
      <el-result
        icon="error"
        :title="error"
        sub-title="无法连接到游戏房间"
      >
        <template #extra>
          <el-button type="primary" @click="handleRetry">重试</el-button>
          <el-button @click="handleBack">返回大厅</el-button>
        </template>
      </el-result>
    </div>

    <!-- 游戏房间内容 -->
    <div v-else class="room-content">
      <!-- 游戏信息栏 -->
      <el-card class="game-info-bar" shadow="never">
        <div class="info-content">
          <div class="game-title">
            <h2>{{ game?.game_type }}</h2>
            <el-tag :type="statusType" size="small">
              {{ statusText }}
            </el-tag>
          </div>
          <div class="game-meta">
            <span>ID: {{ gameId }}</span>
            <span>玩家: {{ game?.players?.length || 0 }} 人</span>
          </div>
        </div>
      </el-card>

      <!-- 主内容区 -->
      <div class="main-area">
        <!-- 左侧：游戏画面 -->
        <div class="game-viewport">
          <VisualizerLoader
            v-if="gameType && gameId"
            :game-type="gameType"
            :game-id="gameId"
            :mode="isWatchMode ? 'viewer' : 'player'"
            @connection-change="handleConnectionChange"
            @state-update="handleStateUpdate"
            @game-event="handleGameEvent"
          />
        </div>

        <!-- 右侧：玩家列表和聊天 -->
        <div class="side-panel">
          <!-- 玩家列表 -->
          <el-card class="players-card" shadow="never">
            <template #header>
              <div class="card-header">
                <span>玩家列表</span>
                <el-tag size="small" type="info">
                  {{ game?.players?.length || 0 }} 人
                </el-tag>
              </div>
            </template>

            <div class="players-list">
              <div
                v-for="player in game?.players"
                :key="player.user_id"
                class="player-item"
                :class="{
                  'is-host': player.user_id === game?.host_user_id,
                  'is-me': player.user_id === currentUserId
                }"
              >
                <el-avatar :size="32">
                  {{ player.username?.charAt(0).toUpperCase() }}
                </el-avatar>
                <div class="player-info">
                  <span class="player-name">
                    {{ player.username }}
                    <el-tag
                      v-if="player.user_id === game?.host_user_id"
                      size="small"
                      type="warning"
                    >
                      房主
                    </el-tag>
                    <el-tag
                      v-if="player.user_id === currentUserId"
                      size="small"
                      type="success"
                    >
                      我
                    </el-tag>
                  </span>
                  <el-tag
                    :type="player.is_connected ? 'success' : 'info'"
                    size="small"
                    effect="plain"
                  >
                    {{ player.is_connected ? '在线' : '离线' }}
                  </el-tag>
                </div>
              </div>
            </div>
          </el-card>

          <!-- 系统事件 -->
          <el-card class="events-card" shadow="never">
            <template #header>
              <div class="card-header">
                <span>游戏事件</span>
                <el-button
                  link
                  size="small"
                  @click="clearEvents"
                >
                  清空
                </el-button>
              </div>
            </template>

            <div class="events-list" ref="eventsListRef">
              <div
                v-for="(event, index) in systemEvents"
                :key="index"
                class="event-item"
              >
                <el-tag :type="getEventType(event.event_type)" size="small">
                  {{ formatEventType(event.event_type) }}
                </el-tag>
                <span class="event-time">
                  {{ formatTime(event.timestamp) }}
                </span>
                <span class="event-data" v-if="event.data">
                  {{ formatEventData(event.data) }}
                </span>
              </div>
              <el-empty
                v-if="systemEvents.length === 0"
                description="暂无事件"
                :image-size="60"
              />
            </div>
          </el-card>
        </div>
      </div>

      <!-- 底部操作栏 -->
      <div class="action-bar">
        <el-button @click="handleBack">
          <el-icon><ArrowLeft /></el-icon>
          返回大厅
        </el-button>

        <div class="game-actions">
          <template v-if="isHost && game?.status === 'waiting'">
            <el-button
              type="primary"
              :disabled="!canStart"
              @click="handleStartGame"
            >
              开始游戏
            </el-button>
          </template>

          <el-button
            v-if="game?.status === 'playing'"
            type="danger"
            @click="handleLeaveGame"
          >
            离开游戏
          </el-button>

          <el-button
            v-if="game?.status === 'finished'"
            @click="handleBack"
          >
            返回大厅
          </el-button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowLeft } from '@element-plus/icons-vue'
import { useGameStateStore } from '@/stores/gameState'
import { useAuthStore } from '@/stores/auth'
import { gamesApi } from '@/api'
import type { Game, GameStatus } from '@/types'
import type { GameClientStatus } from '@/composables/useGameClientCore'
import VisualizerLoader from '@/components/game/VisualizerLoader.vue'

const route = useRoute()
const router = useRouter()
const gameStateStore = useGameStateStore()
const authStore = useAuthStore()

// 游戏ID
const gameId = computed(() => route.params.id as string)

// 模式：参与游戏或观战
const mode = computed(() => (route.meta.mode as string) || 'play')
const isWatchMode = computed(() => mode.value === 'watch')

// 状态
const loading = ref(true)
const error = ref<string | null>(null)
const game = ref<Game | null>(null)

// 连接状态（从 VisualizerLoader 通过事件获取）
const connectionStatus = ref<GameClientStatus>('idle')

// 系统事件列表引用（用于自动滚动）
const eventsListRef = ref<HTMLElement>()

// 计算属性
const connectionStatusText = computed(() => {
  switch (connectionStatus.value) {
    case 'connecting':
      return '正在连接...'
    case 'connected':
      return '已连接'
    case 'error':
      return '连接错误'
    default:
      return '未连接'
  }
})

const connectionAlertType = computed(() => {
  switch (connectionStatus.value) {
    case 'connected':
      return 'success'
    case 'connecting':
      return 'warning'
    case 'error':
      return 'error'
    default:
      return 'info'
  }
})

const gameType = computed(() => game.value?.game_type || '')
const currentUserId = computed(() => authStore.user?.user_id || '')
const isHost = computed(() => game.value?.host_user_id === currentUserId.value)
const canStart = computed(() => {
  if (!game.value) return false
  return game.value.players.length >= 2
})

const statusType = computed(() => {
  const statusMap: Record<GameStatus, string> = {
    waiting: 'info',
    playing: 'success',
    finished: 'info'
  }
  return statusMap[game.value?.status || 'waiting']
})

const statusText = computed(() => {
  const statusMap: Record<GameStatus, string> = {
    waiting: '等待中',
    playing: '进行中',
    finished: '已结束'
  }
  return statusMap[game.value?.status || 'waiting']
})

const systemEvents = computed(() => gameStateStore.systemEvents)

// 事件处理函数

/**
 * 处理连接状态变化
 * 从 VisualizerLoader 组件接收连接状态更新
 */
function handleConnectionChange(status: GameClientStatus) {
  connectionStatus.value = status
  if (status === 'error') {
    ElMessage.warning('连接已断开')
  }
}

/**
 * 处理游戏状态更新
 * 从 VisualizerLoader 组件接收状态更新
 */
function handleStateUpdate(state: any) {
  // 可以在这里处理状态更新，如更新 UI、记录日志等
  console.log('[GameRoom] State updated:', state)
}

/**
 * 处理游戏事件
 * 从 VisualizerLoader 组件接收游戏事件
 */
function handleGameEvent(eventType: string, data: any) {
  // 可以在这里处理游戏事件
  console.log('[GameRoom] Game event:', eventType, data)
}

// 获取游戏信息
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

// 开始游戏
async function handleStartGame() {
  try {
    await ElMessageBox.confirm('确定要开始游戏吗？', '确认', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    await gamesApi.startGame(gameId.value)
    ElMessage.success('游戏已开始')
  } catch (err: any) {
    if (err !== 'cancel') {
      ElMessage.error(err.response?.data?.error || '开始游戏失败')
    }
  }
}

// 离开游戏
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

// 返回大厅
function handleBack() {
  gameStateStore.reset()
  router.push('/')
}

// 重试
async function handleRetry() {
  await fetchGameInfo()
}

// 清空事件
function clearEvents() {
  gameStateStore.systemEvents = []
}

// 格式化事件类型
function formatEventType(type: string): string {
  const typeMap: Record<string, string> = {
    authenticated: '认证',
    player_joined: '加入',
    player_left: '离开',
    game_started: '开始',
    game_ended: '结束',
    game_paused: '暂停',
    game_resumed: '恢复'
  }
  return typeMap[type] || type
}

// 获取事件标签类型
function getEventType(type: string): string {
  const typeMap: Record<string, string> = {
    authenticated: 'success',
    player_joined: 'success',
    player_left: 'info',
    game_started: 'success',
    game_ended: 'warning',
    game_paused: 'warning',
    game_resumed: 'success'
  }
  return typeMap[type] || 'info'
}

// 格式化事件数据
function formatEventData(data: any): string {
  if (!data) return ''
  if (typeof data === 'string') return data
  if (data.nickname) return data.nickname
  if (data.player_id) return data.player_id.slice(0, 8)
  return JSON.stringify(data).slice(0, 50)
}

// 格式化时间
function formatTime(timestamp: string | number): string {
  const date = new Date(timestamp)
  return date.toLocaleTimeString('zh-CN', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit'
  })
}

// 监听系统事件，自动滚动
watch(systemEvents, async () => {
  await nextTick()
  if (eventsListRef.value) {
    eventsListRef.value.scrollTop = eventsListRef.value.scrollHeight
  }
}, { deep: true })

// 组件挂载
onMounted(async () => {
  await fetchGameInfo()
})
</script>

<style scoped lang="scss">
.game-room-page {
  min-height: calc(100vh - 60px);
  display: flex;
  flex-direction: column;
  background: #f5f7fa;
}

.connection-status {
  padding: 16px;
  background: #fff;
  border-bottom: 1px solid #ebeef5;
}

.loading-container,
.error-container {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px;
}

.room-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  padding: 16px;
  gap: 16px;
}

.game-info-bar {
  .info-content {
    display: flex;
    justify-content: space-between;
    align-items: center;

    .game-title {
      display: flex;
      align-items: center;
      gap: 12px;

      h2 {
        margin: 0;
        font-size: 20px;
      }
    }

    .game-meta {
      display: flex;
      gap: 16px;
      color: #606266;
      font-size: 14px;
    }
  }
}

.main-area {
  flex: 1;
  display: flex;
  gap: 16px;
  min-height: 0;
}

.game-viewport {
  flex: 1;
  min-height: 400px;
  background: #fff;
  border-radius: 4px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
  overflow: hidden;
}

.side-panel {
  width: 300px;
  display: flex;
  flex-direction: column;
  gap: 16px;

  .players-card {
    .card-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
    }

    .players-list {
      display: flex;
      flex-direction: column;
      gap: 12px;

      .player-item {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 8px;
        border-radius: 4px;
        transition: background 0.2s;

        &:hover {
          background: #f5f7fa;
        }

        &.is-host {
          background: #fdf6ec;
        }

        &.is-me {
          background: #f0f9ff;
        }

        .player-info {
          flex: 1;
          display: flex;
          flex-direction: column;
          gap: 4px;

          .player-name {
            display: flex;
            align-items: center;
            gap: 8px;
            font-weight: 500;
          }
        }
      }
    }
  }

  .events-card {
    flex: 1;
    display: flex;
    flex-direction: column;

    :deep(.el-card__body) {
      flex: 1;
      overflow: hidden;
      padding: 0;
    }

    .card-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
    }

    .events-list {
      height: 100%;
      overflow-y: auto;
      padding: 12px;

      .event-item {
        display: flex;
        align-items: center;
        gap: 8px;
        padding: 8px 0;
        border-bottom: 1px solid #ebeef5;
        font-size: 13px;

        &:last-child {
          border-bottom: none;
        }

        .event-time {
          color: #909399;
          font-size: 12px;
        }

        .event-data {
          color: #606266;
          flex: 1;
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
        }
      }
    }
  }
}

.action-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px;
  background: #fff;
  border-radius: 4px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);

  .game-actions {
    display: flex;
    gap: 12px;
  }
}

@media (max-width: 768px) {
  .main-area {
    flex-direction: column;

    .side-panel {
      width: 100%;
      flex-direction: row;

      .players-card,
      .events-card {
        flex: 1;
      }
    }
  }
}
</style>
