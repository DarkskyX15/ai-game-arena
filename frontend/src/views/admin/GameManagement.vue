<template>
  <div class="game-management">
    <!-- 搜索栏 -->
    <el-card class="search-card" shadow="never">
      <el-form :model="searchForm" inline>
        <el-form-item label="游戏类型">
          <el-input
            v-model="searchForm.gameType"
            placeholder="搜索游戏类型"
            clearable
            @input="handleFilterChange"
          />
        </el-form-item>
        <el-form-item label="状态">
          <el-select
            v-model="searchForm.status"
            placeholder="选择状态"
            clearable
            style="width: 120px"
            @change="handleFilterChange"
          >
            <el-option label="等待中" value="waiting" />
            <el-option label="进行中" value="playing" />
            <el-option label="已结束" value="finished" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button @click="handleReset">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 游戏列表 -->
    <el-card class="game-list" shadow="never">
      <template #header>
        <div class="card-header">
          <span>游戏列表 ({{ pagination.total }})</span>
          <el-button type="primary" @click="handleRefresh">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
      </template>

      <el-table :data="displayedGames" v-loading="loading" stripe>
        <el-table-column prop="game_id" label="ID" width="220" show-overflow-tooltip />
        <el-table-column prop="game_type" label="游戏类型" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="房主" width="120">
          <template #default="{ row }">
            {{ getHostName(row) }}
          </template>
        </el-table-column>
        <el-table-column label="玩家数" width="100">
          <template #default="{ row }">
            {{ row.players?.length || 0 }}
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button
              type="primary"
              link
              size="small"
              @click="handleViewGame(row)"
            >
              查看
            </el-button>
            <el-button
              v-if="row.status !== 'finished'"
              type="warning"
              link
              size="small"
              @click="handleEndGame(row)"
            >
              结束
            </el-button>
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

      <!-- 分页 -->
      <div class="pagination">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.pageSize"
          :total="pagination.total"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next"
          @size-change="handleSizeChange"
          @current-change="handlePageChange"
        />
      </div>
    </el-card>

    <!-- 游戏详情对话框 -->
    <el-dialog
      v-model="detailDialog.visible"
      title="游戏详情"
      width="600px"
    >
      <el-descriptions :column="2" border v-if="detailDialog.game">
        <el-descriptions-item label="ID">{{ detailDialog.game.game_id }}</el-descriptions-item>
        <el-descriptions-item label="游戏类型">{{ detailDialog.game.game_type }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="getStatusType(detailDialog.game.status)">
            {{ getStatusText(detailDialog.game.status) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="房主">{{ detailDialog.game.host_user }}</el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ formatDate(detailDialog.game.created_at) }}</el-descriptions-item>
        <el-descriptions-item label="开始时间">{{ detailDialog.game.started_at ? formatDate(detailDialog.game.started_at) : '-' }}</el-descriptions-item>
      </el-descriptions>

      <div class="players-section" v-if="detailDialog.game?.players?.length">
        <h4>玩家列表</h4>
        <el-table :data="detailDialog.game.players" size="small" border>
          <el-table-column prop="user_id" label="用户ID" />
          <el-table-column prop="role" label="角色">
            <template #default="{ row }">
              <el-tag :type="row.role === 'host' ? 'danger' : 'info'" size="small">
                {{ row.role === 'host' ? '房主' : '玩家' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="is_connected" label="状态" width="80">
            <template #default="{ row }">
              <el-tag :type="row.is_connected ? 'success' : 'info'" size="small">
                {{ row.is_connected ? '在线' : '离线' }}
              </el-tag>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <template #footer>
        <el-button @click="detailDialog.visible = false">关闭</el-button>
        <el-button
          type="primary"
          @click="$router.push(`/game/${detailDialog.game?.game_id}/room`)"
        >
          进入房间
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, computed, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh } from '@element-plus/icons-vue'
import { adminApi } from '@/api'
import type { Game, GameStatus } from '@/types'

// 搜索表单
const searchForm = reactive({
  gameType: '',
  status: '' as GameStatus | '',
})

// 当前页的游戏列表（从后端获取）
const currentPageGames = ref<Game[]>([])
const loading = ref(false)

// 分页
const pagination = reactive({
  page: 1,
  pageSize: 20,
  total: 0,
})

// 详情对话框
const detailDialog = reactive({
  visible: false,
  game: null as Game | null,
})

// 计算属性：对当前页数据进行前端过滤
const displayedGames = computed(() => {
  let result = currentPageGames.value

  // 前端过滤游戏类型
  if (searchForm.gameType) {
    result = result.filter((game: Game) =>
      game.game_type.toLowerCase().includes(searchForm.gameType.toLowerCase())
    )
  }

  // 前端过滤状态
  if (searchForm.status) {
    result = result.filter((game: Game) => game.status === searchForm.status)
  }

  return result
})

// 获取游戏列表（后端分页）
const fetchGames = async () => {
  loading.value = true
  try {
    // 根据当前页和页面大小请求数据
    const gamesData = (await adminApi.getGames({
      skip: (pagination.page - 1) * pagination.pageSize,
      limit: pagination.pageSize,
    })).data

    if (Array.isArray(gamesData)) {
      currentPageGames.value = gamesData
      // 如果没有过滤条件，使用返回数据的长度作为总数
      // 实际项目中后端应该返回总数，这里简化处理
      if (!searchForm.gameType && !searchForm.status) {
        pagination.total = gamesData.length < pagination.pageSize
          ? (pagination.page - 1) * pagination.pageSize + gamesData.length
          : pagination.page * pagination.pageSize + 1 // 假设还有更多
      }
    } else {
      ElMessage.error('获取游戏列表失败')
    }
  } catch (error) {
    console.error('Failed to fetch games:', error)
    ElMessage.error('获取游戏列表失败')
  } finally {
    loading.value = false
  }
}

// 搜索条件变化时，先在前端过滤当前页数据
// 如果过滤后数据为空，提示用户
const handleFilterChange = () => {
  // 前端实时过滤，不重新请求
  // 如果当前页过滤后没有数据，用户可以通过翻页查看其他页
}

// 重置搜索条件（仅重置过滤条件，不请求后端）
const handleReset = () => {
  searchForm.gameType = ''
  searchForm.status = ''
  // 仅重置过滤条件，显示当前页全部数据
  pagination.page = 1
}

// 刷新：重新从后端获取数据
const handleRefresh = () => {
  // 重置到第一页并重新获取数据
  pagination.page = 1
  fetchGames()
}

// 分页大小变化
const handleSizeChange = (size: number) => {
  pagination.pageSize = size
  pagination.page = 1
  fetchGames()
}

// 页码变化
const handlePageChange = (page: number) => {
  pagination.page = page
  fetchGames()
}

// 监听分页参数变化
watch(() => pagination.page, () => {
  // 翻页时清除前端过滤条件，以获取新页的完整数据
  if (searchForm.gameType || searchForm.status) {
    searchForm.gameType = ''
    searchForm.status = ''
  }
})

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

// 获取房主名称
const getHostName = (game: Game) => {
  return game.host_user || '-'
}

// 格式化日期
const formatDate = (date: string) => {
  return new Date(date).toLocaleString('zh-CN')
}

// 查看游戏
const handleViewGame = (game: Game) => {
  detailDialog.game = game
  detailDialog.visible = true
}

// 结束游戏
const handleEndGame = async (game: Game) => {
  try {
    await ElMessageBox.confirm(
      `确定要结束游戏 "${game.game_type}" 吗？`,
      '确认结束',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )

    // 注意：后端目前没有强制结束游戏的API，只能删除
    ElMessage.warning('强制结束游戏需要后端支持，请使用删除功能')
  } catch {
    // 用户取消
  }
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

    // 后端返回 204 No Content，成功则无异常
    await adminApi.deleteGame(game.game_id)

    ElMessage.success('游戏删除成功')
    fetchGames() // 刷新列表
  } catch (error: any) {
    if (error === 'cancel') {
      // 用户取消，不做处理
      return
    }
    console.error('Failed to delete game:', error)
    ElMessage.error('删除游戏失败')
  }
}

onMounted(() => {
  fetchGames()
})
</script>

<style scoped lang="scss">
.game-management {
  .search-card {
    margin-bottom: 24px;
  }

  .game-list {
    .card-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
  }

  .pagination {
    display: flex;
    justify-content: flex-end;
    margin-top: 24px;
    padding-top: 24px;
    border-top: 1px solid #ebeef5;
  }

  .players-section {
    margin-top: 24px;

    h4 {
      margin: 0 0 16px 0;
      font-size: 16px;
      font-weight: 600;
      color: #303133;
    }
  }
}
</style>
