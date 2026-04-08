<template>
  <el-card
    class="game-card"
    :class="{ 'is-waiting': game.status === 'waiting' }"
    shadow="hover"
    @click="handleClick"
  >
    <div class="game-card-header">
      <div class="game-type">
        <el-icon><VideoPlay /></el-icon>
        <span class="type-name">{{ game.session_name }}</span>
      </div>
      <el-tag :type="statusType" size="small" effect="light">
        {{ statusText }}
      </el-tag>
    </div>

    <div class="game-card-body">
      <div class="player-count">
        <el-icon><User /></el-icon>
        <span>{{ game.players.length }} 人</span>
      </div>
      <div class="host-info">
        <span class="label">房主:</span>
        <span class="value">{{ hostName }}</span>
      </div>
      <div class="create-time">
        <span class="label">创建:</span>
        <span class="value">{{ formatTime(game.created_at) }}</span>
      </div>
    </div>

    <div class="game-card-footer">
      <div class="player-avatars">
        <el-avatar
          v-for="(player, index) in displayedPlayers"
          :key="player.user_id"
          :size="28"
          :style="{ marginLeft: index > 0 ? '-8px' : '0', zIndex: displayedPlayers.length - index }"
        >
          {{ player.username.charAt(0).toUpperCase() }}
        </el-avatar>
        <span v-if="game.players.length > 3" class="more-players">
          +{{ game.players.length - 3 }}
        </span>
      </div>
      <el-button
        type="primary"
        size="small"
        @click.stop="handleJoin"
      >
        直接加入
      </el-button>
      <el-button
        type="info"
        size="small"
        @click.stop="handleWatch"
      >
        观看
      </el-button>
    </div>
  </el-card>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { VideoPlay, User } from '@element-plus/icons-vue'
import type { Game, GameStatus } from '@/types'

interface Props {
  game: Game
}

const props = defineProps<Props>()
const router = useRouter()

const statusType = computed(() => {
  const typeMap: Record<GameStatus, 'success' | 'warning' | 'info'> = {
    waiting: 'success',
    playing: 'warning',
    finished: 'info',
  }
  return typeMap[props.game.status]
})

const statusText = computed(() => {
  const textMap: Record<GameStatus, string> = {
    waiting: '等待中',
    playing: '进行中',
    finished: '已结束',
  }
  return textMap[props.game.status]
})

const hostName = computed(() => {
  return props.game.host_user || '未知'
})

const displayedPlayers = computed(() => {
  return props.game.players.slice(0, 3)
})

function formatTime(timeStr: string): string {
  const date = new Date(timeStr)
  const now = new Date()
  const diff = now.getTime() - date.getTime()

  const minutes = Math.floor(diff / 60000)
  const hours = Math.floor(diff / 3600000)
  const days = Math.floor(diff / 86400000)

  if (minutes < 1) return '刚刚'
  if (minutes < 60) return `${minutes}分钟前`
  if (hours < 24) return `${hours}小时前`
  if (days < 7) return `${days}天前`

  return date.toLocaleDateString('zh-CN')
}

function handleClick() {
  router.push(`/game/${props.game.game_id}`)
}

function handleJoin() {
  router.push(`/room/${props.game.game_id}`)
}

function handleWatch() {
  router.push(`/watch/${props.game.game_id}`)
}
</script>

<style scoped lang="scss">
.game-card {
  cursor: pointer;
  transition: all 0.3s;
  border: 1px solid #e4e7ed;

  &:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
  }

  &.is-waiting {
    border-left: 4px solid #67c23a;
  }

  :deep(.el-card__body) {
    padding: 16px;
  }
}

.game-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;

  .game-type {
    display: flex;
    align-items: center;
    gap: 8px;

    .el-icon {
      font-size: 20px;
      color: #409eff;
    }

    .type-name {
      font-size: 16px;
      font-weight: 600;
      color: #303133;
    }
  }
}

.game-card-body {
  margin-bottom: 16px;

  .player-count,
  .host-info,
  .create-time {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 8px;
    font-size: 14px;
    color: #606266;

    &:last-child {
      margin-bottom: 0;
    }

    .label {
      color: #909399;
    }

    .value {
      color: #606266;
    }
  }

  .player-count {
    .el-icon {
      color: #409eff;
    }
  }
}

.game-card-footer {
  display: flex;
  justify-content: flex-end;
  align-items: center;
  gap: 8px;
  padding-top: 12px;
  border-top: 1px solid #ebeef5;

  .player-avatars {
    display: flex;
    align-items: center;

    .el-avatar {
      border: 2px solid #fff;
      background: #409eff;
      color: #fff;
      font-size: 12px;
    }

    .more-players {
      margin-left: 4px;
      font-size: 12px;
      color: #909399;
    }
  }
}
</style>
