import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { Game, GameStatus } from '@/types'
import { gamesApi } from '@/api'

export const useLobbyStore = defineStore('lobby', () => {
  // State
  const games = ref<Game[]>([])
  const skip = ref(0)
  const limit = ref(20)
  const loading = ref(false)
  const error = ref<string | null>(null)
  const selectedStatus = ref<GameStatus | ''>('')
  const selectedGameType = ref<string>('')
  const hasMore = ref(true)

  // Getters
  const filteredGames = computed(() => {
    let result = games.value
    if (selectedStatus.value) {
      result = result.filter(g => g.status === selectedStatus.value)
    }
    if (selectedGameType.value) {
      result = result.filter(g => g.game_type === selectedGameType.value)
    }
    return result
  })

  // Actions
  async function fetchGames(append = false) {
    loading.value = true
    error.value = null

    try {
      const gamesData = (await gamesApi.getGames({
        skip: skip.value,
        limit: limit.value,
        status: selectedStatus.value || undefined,
      })).data

      if (gamesData) {
        if (append) {
          games.value.push(...gamesData)
        } else {
          games.value = gamesData
        }
        // 根据返回数据量判断是否还有更多
        hasMore.value = gamesData.length === limit.value
        // 更新 skip 为下次请求做准备
        skip.value += gamesData.length
      }
    } catch (err: any) {
      error.value = err.response?.data?.error || '获取游戏列表失败'
      console.error('获取游戏列表失败:', err)
    } finally {
      loading.value = false
    }
  }

  async function refreshGames() {
    skip.value = 0
    hasMore.value = true
    await fetchGames(false)
  }

  async function loadMore() {
    if (hasMore.value && !loading.value) {
      await fetchGames(true)
    }
  }

  function setStatusFilter(status: GameStatus | '') {
    selectedStatus.value = status
    skip.value = 0
    hasMore.value = true
    fetchGames(false)
  }

  function setGameTypeFilter(gameType: string) {
    selectedGameType.value = gameType
  }

  function clearFilters() {
    selectedStatus.value = ''
    selectedGameType.value = ''
    skip.value = 0
    hasMore.value = true
    fetchGames(false)
  }

  return {
    // State
    games,
    skip,
    limit,
    loading,
    error,
    selectedStatus,
    selectedGameType,
    hasMore,
    // Getters
    filteredGames,
    // Actions
    fetchGames,
    refreshGames,
    loadMore,
    setStatusFilter,
    setGameTypeFilter,
    clearFilters,
  }
})
