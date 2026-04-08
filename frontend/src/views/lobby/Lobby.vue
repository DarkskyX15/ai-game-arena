<template>
  <div class="lobby-page">
    <!-- 页面头部 -->
    <div class="lobby-header">
      <h1>游戏大厅</h1>
      <div class="header-actions">
        <el-button
          :icon="Refresh"
          :loading="lobbyStore.loading"
          @click="handleRefresh"
        >
          刷新
        </el-button>
        <el-button
          v-if="authStore.isTrusted"
          type="primary"
          :icon="Plus"
          @click="handleCreateGame"
        >
          创建游戏
        </el-button>
        <el-tooltip
          v-else
          content="只有信任用户和管理员可以创建游戏"
          placement="bottom"
        >
          <el-button
            type="primary"
            :icon="Plus"
            disabled
          >
            创建游戏
          </el-button>
        </el-tooltip>
      </div>
    </div>

    <!-- 筛选栏 -->
    <div class="filter-bar">
      <el-radio-group v-model="selectedStatus" @change="handleStatusChange">
        <el-radio-button value="">全部</el-radio-button>
        <el-radio-button value="waiting">等待中</el-radio-button>
        <el-radio-button value="playing">进行中</el-radio-button>
        <el-radio-button value="finished">已结束</el-radio-button>
      </el-radio-group>

      <el-input
        v-model="searchQuery"
        placeholder="搜索房间名称或游戏ID"
        :prefix-icon="Search"
        clearable
        style="width: 250px"
      />
    </div>

    <!-- 游戏列表 -->
    <div v-if="lobbyStore.loading && lobbyStore.games.length === 0" class="loading-container">
      <el-skeleton :rows="5" animated />
    </div>

    <div v-else-if="filteredGames.length === 0" class="empty-container">
      <el-empty description="暂无游戏">
        <template #description>
          <p>暂无符合条件的游戏</p>
          <p v-if="authStore.isTrusted" class="empty-hint">点击右上角"创建游戏"开始一局新游戏</p>
          <p v-else class="empty-hint">请联系管理员创建游戏</p>
        </template>
        <el-button v-if="authStore.isTrusted" type="primary" @click="handleCreateGame">创建游戏</el-button>
      </el-empty>
    </div>

    <div v-else class="games-grid">
      <GameCard
        v-for="game in filteredGames"
        :key="game.game_id"
        :game="game"
      />
    </div>

    <!-- 加载更多 -->
    <div v-if="lobbyStore.hasMore" class="load-more">
      <el-button
        :loading="lobbyStore.loading"
        @click="handleLoadMore"
      >
        加载更多
      </el-button>
    </div>

    <!-- 统计信息 -->
    <div class="stats-bar">
      <span>已加载 {{ lobbyStore.games.length }} 个游戏</span>
      <span v-if="lobbyStore.selectedStatus">
        · {{ statusText }}: {{ filteredGames.length }}
      </span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { Refresh, Plus, Search } from '@element-plus/icons-vue'
import { useLobbyStore } from '@/stores/lobby'
import { useAuthStore } from '@/stores/auth'
import GameCard from '@/components/game/GameCard.vue'
import type { GameStatus } from '@/types'

const router = useRouter()
const lobbyStore = useLobbyStore()
const authStore = useAuthStore()

const selectedStatus = ref<GameStatus | ''>('')
const searchQuery = ref('')

const statusText = computed(() => {
  const map: Record<string, string> = {
    waiting: '等待中',
    playing: '进行中',
    finished: '已结束',
  }
  return map[selectedStatus.value] || ''
})

const filteredGames = computed(() => {
  let result = lobbyStore.games

  if (searchQuery.value) {
    const query = searchQuery.value.toLowerCase()
    result = result.filter(game =>
      game.session_name.toLowerCase().includes(query) ||
      game.game_id.toLowerCase().includes(query)
    )
  }

  return result
})

onMounted(() => {
  lobbyStore.refreshGames()
})

watch(selectedStatus, (newStatus) => {
  lobbyStore.setStatusFilter(newStatus)
})

function handleRefresh() {
  lobbyStore.refreshGames()
}

function handleLoadMore() {
  lobbyStore.loadMore()
}

function handleCreateGame() {
  router.push('/game/create')
}

function handleStatusChange(status: GameStatus | '') {
  lobbyStore.setStatusFilter(status)
}
</script>

<style scoped lang="scss">
.lobby-page {
  padding: 24px;
  max-width: 1400px;
  margin: 0 auto;
}

.lobby-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;

  h1 {
    margin: 0;
    font-size: 28px;
    color: #303133;
  }

  .header-actions {
    display: flex;
    gap: 12px;
  }
}

.filter-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
  padding: 16px;
  background: #f5f7fa;
  border-radius: 8px;
}

.loading-container {
  padding: 40px;
}

.empty-container {
  padding: 60px 0;

  .empty-hint {
    color: #909399;
    font-size: 14px;
    margin-top: 8px;
  }
}

.games-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 20px;
  margin-bottom: 32px;
}

.load-more {
  text-align: center;
  margin-bottom: 24px;
}

.stats-bar {
  text-align: center;
  color: #909399;
  font-size: 14px;
  padding: 16px 0;
  border-top: 1px solid #ebeef5;
}

@media (max-width: 768px) {
  .lobby-page {
    padding: 16px;
  }

  .lobby-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 16px;

    h1 {
      font-size: 24px;
    }
  }

  .filter-bar {
    flex-direction: column;
    gap: 16px;
    align-items: stretch;

    :deep(.el-radio-group) {
      display: flex;
      flex-wrap: wrap;
      justify-content: center;
    }
  }

  .games-grid {
    grid-template-columns: 1fr;
  }
}
</style>
