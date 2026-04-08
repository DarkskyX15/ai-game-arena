<template>
  <div class="admin-dashboard">
    <!-- 统计卡片 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :xs="24" :sm="12" :lg="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-icon user-icon">
            <el-icon><User /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ stats.totalUsers }}</div>
            <div class="stat-label">总用户数</div>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="12" :lg="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-icon game-icon">
            <el-icon><Trophy /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ stats.totalGames }}</div>
            <div class="stat-label">总游戏数</div>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="12" :lg="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-icon active-icon">
            <el-icon><VideoPlay /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ stats.activeGames }}</div>
            <div class="stat-label">进行中游戏</div>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="12" :lg="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-icon waiting-icon">
            <el-icon><Timer /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ stats.waitingGames }}</div>
            <div class="stat-label">等待中游戏</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 最近游戏 -->
    <el-card class="recent-games" shadow="never">
      <template #header>
        <div class="card-header">
          <span>最近游戏</span>
          <el-button type="primary" link @click="$router.push('/admin/games')">
            查看全部
          </el-button>
        </div>
      </template>

      <el-table :data="recentGames" v-loading="loading" stripe>
        <el-table-column prop="game_id" label="ID" width="200" show-overflow-tooltip />
        <el-table-column prop="game_type" label="游戏类型" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button
              type="danger"
              link
              size="small"
              @click="handleDeleteGame(row)"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { User, Trophy, VideoPlay, Timer } from '@element-plus/icons-vue'
import { adminApi } from '@/api'
import type { Game, GameStatus } from '@/types'

// 统计数据
const stats = ref({
  totalUsers: 0,
  totalGames: 0,
  activeGames: 0,
  waitingGames: 0,
})

// 最近游戏
const recentGames = ref<Game[]>([])
const loading = ref(false)

// 获取统计数据
const fetchStats = async () => {
  loading.value = true
  try {
    // 并行获取用户数量、游戏数量和最近游戏列表
    const [usersCountRes, gamesCountRes, gamesRes] = await Promise.all([
      adminApi.getUsersCount(),
      adminApi.getGamesCount(),
      adminApi.getGames({ limit: 5 }),
    ])

    // 处理用户数量统计
    const usersCount = usersCountRes.data
    if (usersCount) {
      stats.value.totalUsers = usersCount.total
    }

    // 处理游戏数量统计
    const gamesCount = gamesCountRes.data
    if (gamesCount) {
      stats.value.totalGames = gamesCount.total
    }

    // 处理最近游戏列表
    const games = gamesRes.data
    if (Array.isArray(games)) {
      recentGames.value = games
        .sort((a: Game, b: Game) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())
    }
  } catch (error) {
    console.error('Failed to fetch stats:', error)
  } finally {
    loading.value = false
  }
}

// 获取状态类型
const getStatusType = (status: GameStatus) => {
  switch (status) {
    case 'waiting':
      return 'info'
    case 'playing':
      return 'success'
    case 'finished':
      return 'danger'
    default:
      return 'info'
  }
}

// 获取状态文本
const getStatusText = (status: GameStatus) => {
  switch (status) {
    case 'waiting':
      return '等待中'
    case 'playing':
      return '进行中'
    case 'finished':
      return '已结束'
    default:
      return status
  }
}

// 格式化日期
const formatDate = (date: string) => {
  return new Date(date).toLocaleString('zh-CN')
}

// 删除游戏
const handleDeleteGame = async (game: Game) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除游戏 "${game.game_type}" 吗？此操作不可恢复。`,
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )

    // 调用删除API
    await adminApi.deleteGame(game.game_id)
    ElMessage.success('游戏删除成功')
    fetchStats() // 刷新数据
  } catch (error: any) {
    if (error === 'cancel') {
      // 用户取消
      return
    }
    console.error('Failed to delete game:', error)
    ElMessage.error('删除游戏失败')
  }
}

onMounted(() => {
  fetchStats()
})
</script>

<style scoped lang="scss">
.admin-dashboard {
  .stats-row {
    margin-bottom: 24px;
  }

  .stat-card {
    display: flex;
    align-items: center;
    padding: 20px;
    margin-bottom: 20px;

    :deep(.el-card__body) {
      display: flex;
      align-items: center;
      width: 100%;
      padding: 0;
    }

    .stat-icon {
      width: 60px;
      height: 60px;
      border-radius: 8px;
      display: flex;
      align-items: center;
      justify-content: center;
      margin-right: 16px;

      .el-icon {
        font-size: 28px;
        color: #fff;
      }

      &.user-icon {
        background-color: #409eff;
      }

      &.game-icon {
        background-color: #67c23a;
      }

      &.active-icon {
        background-color: #e6a23c;
      }

      &.waiting-icon {
        background-color: #909399;
      }
    }

    .stat-content {
      flex: 1;

      .stat-value {
        font-size: 28px;
        font-weight: 600;
        color: #303133;
        line-height: 1.2;
      }

      .stat-label {
        font-size: 14px;
        color: #909399;
        margin-top: 4px;
      }
    }
  }

  .recent-games {
    .card-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
  }
}
</style>
