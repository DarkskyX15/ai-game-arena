<template>
  <div class="game-detail-page">
    <!-- 加载中 -->
    <div v-if="loading" class="loading-container">
      <el-skeleton :rows="10" animated />
    </div>

    <!-- 错误 -->
    <div v-else-if="error" class="error-container">
      <el-result
        icon="error"
        :title="error"
        sub-title="请检查游戏ID是否正确"
      >
        <template #extra>
          <el-button type="primary" @click="handleBack">返回大厅</el-button>
        </template>
      </el-result>
    </div>

    <!-- 游戏详情 -->
    <div v-else-if="game" class="game-content">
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
      <!-- 头部信息 -->
      <el-card class="game-header-card">
        <div class="game-header">
          <div class="game-info">
            <h1>{{ game.session_name }}</h1>
            <div class="game-meta">
              <el-tag :type="statusType" size="large" effect="light">
                {{ statusText }}
              </el-tag>
              <span class="game-id">
                ID: {{ game.game_id }}
                <el-button
                  link
                  type="primary"
                  size="small"
                  @click="copyGameId"
                >
                  <el-icon><DocumentCopy /></el-icon>
                </el-button>
              </span>
              <span class="create-time">创建于 {{ formatTime(game.created_at) }}</span>
            </div>
          </div>
          <div class="game-actions">
            <template v-if="authStore.isLoggedIn">
              <!-- 加入游戏按钮：已开始游戏则禁用 -->
              <el-button
                type="primary"
                :disabled="game.status !== 'waiting'"
                @click="handleJoin"
              >
                加入游戏
              </el-button>
              <!-- 房主额外显示开始游戏按钮 -->
              <el-button
                v-if="isHost"
                type="success"
                :disabled="game.status !== 'waiting'"
                @click="handleStartGame"
              >
                开始游戏
              </el-button>
              <!-- 房主额外显示解散游戏按钮 -->
              <el-button
                v-if="isHost"
                type="danger"
                @click="handleDestroyGame"
              >
                解散游戏
              </el-button>
              <!-- 观看按钮 -->
              <el-button
                type="info"
                @click="handleWatch"
              >
                观看
              </el-button>
            </template>
            <el-button @click="handleBack">返回大厅</el-button>
          </div>
        </div>
      </el-card>

      <!-- 主体内容 -->
      <div class="game-body">
        <!-- 左侧：玩家列表 -->
        <el-card class="players-card">
          <template #header>
            <div class="card-header">
              <span>玩家列表 ({{ game.players.length }})</span>
              <el-tag v-if="game.config?.max_players" type="info" size="small">
                最大 {{ game.config.max_players }} 人
              </el-tag>
            </div>
          </template>

          <div class="players-list">
            <div
              v-for="player in game.players"
              :key="player.user_id"
              class="player-item"
              :class="{ 'is-host': player.role === 'host', 'is-me': isCurrentUser(player.user_id) }"
            >
              <div class="player-avatar">
                <el-avatar :size="40">
                  {{ player.username.charAt(0).toUpperCase() }}
                </el-avatar>
                <div v-if="player.role === 'host'" class="host-badge">房主</div>
              </div>
              <div class="player-info">
                <div class="player-name">
                  {{ player.username }}
                  <span v-if="isCurrentUser(player.user_id)" class="me-tag">我</span>
                </div>
                <div class="player-status">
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
          </div>
        </el-card>

        <!-- 右侧：游戏配置 -->
        <el-card class="config-card">
          <template #header>
            <span>游戏配置</span>
          </template>

          <div class="config-list">
            <div class="config-item">
              <span class="config-label">游戏类型</span>
              <span class="config-value">{{ game.game_type }}</span>
            </div>
            <div class="config-item">
              <span class="config-label">当前状态</span>
              <span class="config-value">{{ statusText }}</span>
            </div>
            <div class="config-item">
              <span class="config-label">玩家数量</span>
              <span class="config-value">{{ game.players.length }} / {{ game.config?.max_players || '-' }}</span>
            </div>
            <template v-if="game.config && Object.keys(game.config).length > 0">
              <el-divider />
              <div
                v-for="(value, key) in displayedConfig"
                :key="key"
                class="config-item"
              >
                <span class="config-label">{{ formatConfigKey(key) }}</span>
                <span class="config-value">{{ formatConfigValue(value) }}</span>
              </div>
            </template>
          </div>
        </el-card>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { DocumentCopy, CircleCloseFilled } from '@element-plus/icons-vue'
import { gamesApi } from '@/api'
import { useAuthStore } from '@/stores/auth'
import type { Game } from '@/types'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

const game = ref<Game | null>(null)
const loading = ref(true)
const error = ref<string | null>(null)

// 错误对话框状态
const errorDialogVisible = ref(false)
const errorDialogTitle = ref('')
const errorDialogMessage = ref('')
const errorDialogDetails = ref('')

const gameId = computed(() => route.params.id as string)

const statusType = computed(() => {
  const typeMap = {
    waiting: 'success',
    playing: 'warning',
    finished: 'info',
  }
  return typeMap[game.value?.status || 'waiting']
})

const statusText = computed(() => {
  const textMap = {
    waiting: '等待中',
    playing: '进行中',
    finished: '已结束',
  }
  return textMap[game.value?.status || 'waiting']
})

const isHost = computed(() => {
  if (!game.value || !authStore.user) return false
  return game.value.host_user_id === authStore.user.user_id
})

const displayedConfig = computed(() => {
  if (!game.value?.config) return {}
  // 过滤掉 max_players，因为已经在上面显示了
  const { max_players, ...rest } = game.value.config
  return rest
})

onMounted(async () => {
  await fetchGameDetail()
})

async function fetchGameDetail() {
  loading.value = true
  error.value = null

  try {
    const gameData = (await gamesApi.getGame(gameId.value)).data
    if (gameData) {
      game.value = gameData
    } else {
      error.value = '游戏不存在'
    }
  } catch (err: any) {
    error.value = err.response?.data?.error || '获取游戏详情失败'
  } finally {
    loading.value = false
  }
}

function isCurrentUser(userId: string): boolean {
  return authStore.user?.user_id === userId
}

function formatTime(timeStr: string): string {
  return new Date(timeStr).toLocaleString('zh-CN')
}

function formatConfigKey(key: string): string {
  const keyMap: Record<string, string> = {
    board_size: '棋盘大小',
    win_length: '连线长度',
    time_limit: '时间限制',
    allow_undo: '允许悔棋',
    komi: '贴目',
  }
  return keyMap[key] || key
}

function formatConfigValue(value: any): string {
  if (typeof value === 'boolean') {
    return value ? '是' : '否'
  }
  return String(value)
}

async function copyGameId() {
  try {
    await navigator.clipboard.writeText(game.value?.game_id || '')
    ElMessage.success('游戏ID已复制到剪贴板')
  } catch (err) {
    ElMessage.error('复制失败，请手动复制')
  }
}

async function handleJoin() {
  // 跳转到游戏房间页面，WebSocket 连接时会自动加入
  router.push(`/room/${gameId.value}`)
}

async function handleStartGame() {
  try {
    await gamesApi.startGame(gameId.value)
    ElMessage.success('游戏已开始')
    // 刷新游戏详情
    await fetchGameDetail()
  } catch (err: any) {
    const errorData = err.response?.data
    const errorMessage = errorData?.detail?.message || '开始游戏失败'
    const errorDetails = JSON.stringify(errorData, null, 2)
    
    errorDialogTitle.value = '开始游戏失败'
    errorDialogMessage.value = errorMessage
    errorDialogDetails.value = errorDetails
    errorDialogVisible.value = true
  }
}

async function handleDestroyGame() {
  try {
    await ElMessageBox.confirm('确定要解散这个游戏吗？此操作不可恢复。', '警告', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })

    await gamesApi.destroyGame(gameId.value)
    ElMessage.success('游戏已解散')
    router.push('/')
  } catch (err: any) {
    if (err !== 'cancel') {
      const errorData = err.response?.data
      const errorMessage = errorData?.error || errorData?.detail?.message || '解散游戏失败'
      const errorDetails = JSON.stringify(errorData, null, 2)
      
      errorDialogTitle.value = '解散游戏失败'
      errorDialogMessage.value = errorMessage
      errorDialogDetails.value = errorDetails
      errorDialogVisible.value = true
    }
  }
}

function handleWatch() {
  router.push(`/watch/${gameId.value}`)
}

function handleBack() {
  router.push('/')
}
</script>

<style scoped lang="scss">
.game-detail-page {
  padding: 24px;
  max-width: 1200px;
  margin: 0 auto;
}

.loading-container,
.error-container {
  padding: 60px 0;
}

.game-content {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.game-header-card {
  :deep(.el-card) {
    border: none;
  }

  :deep(.el-card__body) {
    padding: 20px;
  }
}

.game-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  flex-wrap: wrap;
  gap: 16px;

  .game-info {
    h1 {
      margin: 0 0 12px 0;
      font-size: 24px;
      color: #303133;
    }

    .game-meta {
      display: flex;
      align-items: center;
      gap: 16px;
      flex-wrap: wrap;

      .game-id {
        font-family: monospace;
        color: #909399;
        font-size: 14px;
      }

      .create-time {
        color: #909399;
        font-size: 14px;
      }
    }
  }

  .game-actions {
    display: flex;
    gap: 12px;
    flex-wrap: wrap;
  }
}

.game-body {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;

  @media (max-width: 768px) {
    grid-template-columns: 1fr;
  }
}

.players-card,
.config-card {
  :deep(.el-card__header) {
    font-weight: 500;
  }
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.players-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.player-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  border-radius: 8px;
  background: #f5f7fa;
  transition: all 0.3s;

  &.is-host {
    background: #fdf6ec;
    border: 1px solid #f5dab1;
  }

  &.is-me {
    background: #ecf5ff;
    border: 1px solid #b3d8ff;
  }

  &.empty-slot {
    opacity: 0.6;
    background: #fafafa;
    border: 1px dashed #dcdfe6;
  }

  .player-avatar {
    position: relative;

    .host-badge {
      position: absolute;
      bottom: -4px;
      right: -4px;
      background: #e6a23c;
      color: #fff;
      font-size: 10px;
      padding: 2px 6px;
      border-radius: 10px;
    }
  }

  .player-info {
    flex: 1;

    .player-name {
      font-weight: 500;
      color: #303133;
      margin-bottom: 4px;

      .me-tag {
        font-size: 12px;
        color: #409eff;
        margin-left: 8px;
      }
    }

    .player-status {
      font-size: 12px;
    }
  }
}

.config-list {
  .config-item {
    display: flex;
    justify-content: space-between;
    padding: 12px 0;
    border-bottom: 1px solid #ebeef5;

    &:last-child {
      border-bottom: none;
    }

    .config-label {
      color: #606266;
    }

    .config-value {
      color: #303133;
      font-weight: 500;
    }
  }
}

.game-hint {
  margin-top: 8px;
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
  .game-detail-page {
    padding: 16px;
  }

  .game-header {
    flex-direction: column;

    .game-info {
      h1 {
        font-size: 20px;
      }
    }
  }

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
