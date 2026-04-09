<template>
  <div class="side-panel" :class="{ 'open': isOpen }">
    <div class="panel-inner">
      <!-- Panel Header -->
      <div class="panel-header">
        <div class="header-left">
          <div class="logo">
            <img src="@/assets/vue.svg" alt="logo" class="logo-icon" />
            <span class="logo-text">AI Game Arena</span>
          </div>
          <el-tag :type="mode === 'player' ? 'success' : 'info'" size="small" effect="light">
            {{ mode === 'player' ? '玩家模式' : '观战模式' }}
          </el-tag>
        </div>
        <el-button link class="close-btn" @click="handleClose">
          <el-icon :size="20"><Close /></el-icon>
        </el-button>
      </div>

      <!-- Game Info Section -->
      <div class="panel-section game-info-section">
        <div class="section-title">游戏信息</div>
        <div class="info-list" v-if="game">
          <div class="info-item">
            <span class="label">房间名称</span>
            <span class="value">{{ game.session_name }}</span>
          </div>
          <div class="info-item">
            <span class="label">游戏类型</span>
            <span class="value">{{ game.game_type }}</span>
          </div>
          <div class="info-item">
            <span class="label">游戏状态</span>
            <el-tag :type="statusType" size="small">
              {{ statusText }}
            </el-tag>
          </div>
          <div class="info-item">
            <span class="label">游戏 ID</span>
            <span class="value">{{ game.game_id }}</span>
          </div>
          <div class="info-item">
            <span class="label">创建时间</span>
            <span class="value">{{ formatTime(game.created_at) }}</span>
          </div>
        </div>
      </div>

      <!-- Action Buttons Section -->
      <div class="panel-section action-section">
        <div class="section-title">操作</div>
        <div class="action-buttons">
          <el-button
            v-if="isHost && game?.status === 'waiting'"
            type="success"
            :disabled="!canStart"
            @click="handleStartGame"
          >
            开始游戏
          </el-button>
          <el-button type="danger" @click="handleLeaveGame">
            退出房间
          </el-button>
        </div>
      </div>

      <!-- Player List Section -->
      <div class="panel-section player-section">
        <div class="section-header">
          <span class="section-title">玩家列表</span>
          <el-tag type="info" size="small">
            {{ game?.players?.length || 0 }} 人
          </el-tag>
        </div>
        <div class="player-list">
          <div
            v-for="player in game?.players"
            :key="player.user_id"
            class="player-item"
            :class="{
              'is-host': player.user_id === game?.host_user_id,
              'is-me': player.user_id === currentUserId
            }"
          >
            <el-avatar :size="36">
              {{ player.username?.charAt(0).toUpperCase() }}
            </el-avatar>
            <div class="player-info">
              <span class="player-name">
                {{ player.username }}
                <el-tag
                  v-if="player.user_id === game?.host_user_id"
                  size="small"
                  type="warning"
                  effect="plain"
                >
                  房主
                </el-tag>
                <el-tag
                  v-if="player.user_id === currentUserId"
                  size="small"
                  type="success"
                  effect="plain"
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
          <el-empty
            v-if="!game?.players || game.players.length === 0"
            description="暂无玩家"
            :image-size="60"
          />
        </div>
        <div class="refresh-button">
          <el-button @click="handleRefresh" :loading="refreshing" block>
            <el-icon><Refresh /></el-icon>
            刷新数据
          </el-button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Close, Refresh } from '@element-plus/icons-vue'
import type { Game, GameStatus } from '@/types'

interface Props {
  game: Game | null
  mode: 'player' | 'viewer'
  isHost: boolean
  currentUserId?: string
  isOpen: boolean
}

const props = withDefaults(defineProps<Props>(), {
  currentUserId: ''
})

const emit = defineEmits<{
  close: []
  refresh: []
  startGame: []
  leaveGame: []
}>()

const canStart = computed(() => {
  if (!props.game) return false
  return props.game.players.length >= 2
})

const statusType = computed(() => {
  const statusMap: Record<GameStatus, string> = {
    waiting: 'info',
    playing: 'success',
    finished: 'info'
  }
  return statusMap[props.game?.status || 'waiting']
})

const statusText = computed(() => {
  const statusMap: Record<GameStatus, string> = {
    waiting: '等待中',
    playing: '进行中',
    finished: '已结束'
  }
  return statusMap[props.game?.status || 'waiting']
})

const refreshing = computed(() => false)

function handleClose() {
  emit('close')
}

function handleRefresh() {
  emit('refresh')
}

function handleStartGame() {
  emit('startGame')
}

function handleLeaveGame() {
  emit('leaveGame')
}

function formatTime(timeStr: string): string {
  const date = new Date(timeStr)
  return date.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}
</script>

<style scoped lang="scss">
.side-panel {
  position: fixed;
  top: 0;
  right: 0;
  bottom: 0;
  width: 320px;
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  box-shadow: -4px 0 16px rgba(0, 0, 0, 0.1);
  z-index: 1000;
  overflow-y: auto;
}

.panel-inner {
  display: flex;
  flex-direction: column;
  height: 100%;
  padding: 16px;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;

  .header-left {
    display: flex;
    flex-direction: column;
    gap: 8px;

    .logo {
      display: flex;
      align-items: center;
      gap: 8px;

      .logo-icon {
        width: 24px;
        height: 24px;
      }

      .logo-text {
        font-size: 14px;
        font-weight: 600;
        color: #303133;
      }
    }
  }

  .close-btn {
    padding: 4px;
    border-radius: 4px;
    transition: background 0.2s;

    &:hover {
      background: #f5f7fa;
    }
  }
}

.panel-section {
  margin-top: 20px;
  padding-top: 20px;
  border-top: 1px solid #ebeef5;

  &:first-child {
    margin-top: 0;
    padding-top: 0;
    border-top: none;
  }
}

.section-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 12px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.game-info-section {
  .info-list {
    display: flex;
    flex-direction: column;
    gap: 12px;

    .info-item {
      display: flex;
      justify-content: space-between;
      align-items: center;

      .label {
        font-size: 13px;
        color: #606266;
      }

      .value {
        font-size: 13px;
        color: #303133;
        font-weight: 500;
        text-align: right;
        max-width: 180px;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
    }
  }
}

.action-section {
  .action-buttons {
    display: flex;
    flex-direction: column;
    gap: 12px;
    align-items: stretch;

    .el-button {
      width: 100%;
      margin: 0;
    }
  }
}

.player-section {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;

  .player-list {
    flex: 1;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 12px;
    padding-right: 4px;

    .player-item {
      display: flex;
      align-items: center;
      gap: 12px;
      padding: 8px;
      border-radius: 8px;
      background: #f5f7fa;
      transition: background 0.2s;

      &:hover {
        background: #ecf5ff;
      }

      &.is-host {
        background: #fdf6ec;
      }

      &.is-me {
        background: #f0f9ff;
        border: 1px solid #409eff;
      }

      .player-info {
        flex: 1;
        display: flex;
        flex-direction: column;
        gap: 6px;

        .player-name {
          display: flex;
          align-items: center;
          gap: 6px;
          font-size: 14px;
          font-weight: 500;
          color: #303133;
        }
      }
    }
  }

  .refresh-button {
    margin-top: 12px;
  }
}
</style>
