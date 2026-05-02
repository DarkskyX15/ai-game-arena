import { defineStore } from 'pinia';
import { ref, computed } from 'vue';
import type { VisualizerInstance, DevEvent } from '@/types';
import type { VisualizerObject } from '@/composables/visualizerTypes';

export const useVisualizerTabsStore = defineStore('visualizerTabs', () => {
  // ============================================
  // State
  // ============================================

  /** Visualizer 实例列表 */
  const instances = ref<VisualizerInstance[]>([]);

  /** 当前激活的实例 ID */
  const activeInstanceId = ref<string>('');

  /** 共享游戏状态（所有 Visualizer 实例逻辑上相同） */
  const gameState = ref<any>({});

  /** VisualizerObject 引用表（key=instanceId, value=桥接对象） */
  const _visualizerObjects = new Map<string, VisualizerObject>();

  // ============================================
  // Getters
  // ============================================

  /** 当前激活的实例 */
  const activeInstance = computed(() => {
    return instances.value.find(inst => inst.id === activeInstanceId.value) || null;
  });

  /** 实例数量 */
  const instanceCount = computed(() => instances.value.length);

  /** 是否有实例 */
  const hasInstances = computed(() => instances.value.length > 0);

  // ============================================
  // Actions
  // ============================================

  /**
   * 添加新的 Visualizer 实例
   */
  function addInstance(playerId: string, nickname: string, mode: 'player' | 'viewer' = 'player'): string {
    const id = `visualizer-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
    
    const newInstance: VisualizerInstance = {
      id,
      playerId,
      nickname,
      mode,
      gameId: '',
      events: [],
    };

    instances.value.push(newInstance);
    activeInstanceId.value = id;
    
    return id;
  }

  /**
   * 移除指定实例
   */
  function removeInstance(id: string): void {
    const index = instances.value.findIndex(inst => inst.id === id);
    if (index === -1) return;

    instances.value.splice(index, 1);

    // 如果删除的是当前激活的实例，切换到相邻实例
    if (activeInstanceId.value === id) {
      if (instances.value.length > 0) {
        // 优先切换到前一个，如果没有则切换到第一个
        const newIndex = Math.min(index, instances.value.length - 1);
        activeInstanceId.value = instances.value[Math.max(0, newIndex)].id;
      } else {
        activeInstanceId.value = '';
      }
    }
  }

  /**
   * 切换到指定实例
   */
  function switchToInstance(id: string): void {
    if (instances.value.some(inst => inst.id === id)) {
      activeInstanceId.value = id;
    }
  }

  /**
   * 获取指定实例
   */
  function getInstance(id: string): VisualizerInstance | null {
    return instances.value.find(inst => inst.id === id) || null;
  }

  /**
   * 更新实例数据
   */
  function updateInstance(id: string, updates: Partial<VisualizerInstance>): void {
    const instance = instances.value.find(inst => inst.id === id);
    if (instance) {
      Object.assign(instance, updates);
    }
  }

  /**
   * 添加事件到指定实例
   */
  function addEvent(id: string, event: DevEvent): void {
    const instance = instances.value.find(inst => inst.id === id);
    if (instance) {
      instance.events.push(event);
      // 限制事件数量
      if (instance.events.length > 1000) {
        instance.events.shift();
      }
    }
  }

  /**
   * 按 playerId 路由添加事件到 Visualizer 实例
   *
   * 由 websocket store 在收到 game_event (S2C) 时调用。
   * - targetPlayerId 为 null 时：广播到所有实例
   * - targetPlayerId 为具体值时：仅路由到 playerId 匹配的实例
   */
  function addEventByPlayerId(targetPlayerId: string | null, event: DevEvent): void {
    if (targetPlayerId === null) {
      for (const inst of instances.value) {
        inst.events.push(event);
        if (inst.events.length > 1000) {
          inst.events.shift();
        }
      }
    } else {
      for (const inst of instances.value) {
        if (inst.playerId === targetPlayerId) {
          inst.events.push(event);
          if (inst.events.length > 1000) {
            inst.events.shift();
          }
        }
      }
    }
  }

  /**
   * 清空所有实例
   */
  function clearAll(): void {
    instances.value = [];
    activeInstanceId.value = '';
    gameState.value = {};
    _visualizerObjects.clear();
  }

  /**
   * 批量同步游戏状态到所有 Visualizer 实例
   */
  function updateGameState(payload: { game_id: string; state: any; version?: number }): void {
    const { game_id, state } = payload;
    gameState.value = state;
    for (const inst of instances.value) {
      inst.gameId = game_id;
    }
  }

  function registerVisualizerObject(id: string, obj: VisualizerObject): void {
    _visualizerObjects.set(id, obj);
  }

  function unregisterVisualizerObject(id: string): void {
    _visualizerObjects.delete(id);
  }

  function forEachVisualizerObject(
    fn: (id: string, playerId: string, obj: VisualizerObject) => void
  ): void {
    for (const inst of instances.value) {
      const obj = _visualizerObjects.get(inst.id);
      if (obj) {
        fn(inst.id, inst.playerId, obj);
      }
    }
  }

  return {
    // State
    instances,
    activeInstanceId,
    gameState,

    // Getters
    activeInstance,
    instanceCount,
    hasInstances,

    // Actions
    addInstance,
    removeInstance,
    switchToInstance,
    getInstance,
    updateInstance,
    addEvent,
    addEventByPlayerId,
    clearAll,
    updateGameState,
    registerVisualizerObject,
    unregisterVisualizerObject,
    forEachVisualizerObject,
  };
});
