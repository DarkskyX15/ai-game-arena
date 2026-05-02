import { defineStore } from 'pinia';
import { ref, computed } from 'vue';
import type { RendererInstance, DevEvent } from '@/types';

export const useRendererTabsStore = defineStore('rendererTabs', () => {
  // ============================================
  // State
  // ============================================

  /** Renderer 实例列表 */
  const instances = ref<RendererInstance[]>([]);

  /** 当前激活的实例 ID */
  const activeInstanceId = ref<string>('');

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
   * 添加新的 Renderer 实例
   */
  function addInstance(playerId: string, nickname: string): string {
    const id = `renderer-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
    
    const newInstance: RendererInstance = {
      id,
      playerId,
      nickname,
      clientEvents: [],
      rendererEvents: [],
      rendererLogs: [],
      filteredState: {},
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
  function getInstance(id: string): RendererInstance | null {
    return instances.value.find(inst => inst.id === id) || null;
  }

  /**
   * 更新实例数据
   */
  function updateInstance(id: string, updates: Partial<RendererInstance>): void {
    const instance = instances.value.find(inst => inst.id === id);
    if (instance) {
      Object.assign(instance, updates);
    }
  }

  /**
   * 添加客户端事件到指定实例
   */
  function addClientEvent(id: string, event: DevEvent): void {
    const instance = instances.value.find(inst => inst.id === id);
    if (instance) {
      instance.clientEvents.push(event);
      // 限制事件数量
      if (instance.clientEvents.length > 1000) {
        instance.clientEvents.shift();
      }
    }
  }

  /**
   * 添加 Renderer 事件到指定实例
   */
  function addRendererEvent(id: string, event: DevEvent): void {
    const instance = instances.value.find(inst => inst.id === id);
    if (instance) {
      instance.rendererEvents.push(event);
      if (instance.rendererEvents.length > 1000) {
        instance.rendererEvents.shift();
      }
    }
  }

  /**
   * 添加日志到指定实例
   */
  function addLog(id: string, level: string, message: string): void {
    const instance = instances.value.find(inst => inst.id === id);
    if (instance) {
      instance.rendererLogs.push({
        timestamp: Date.now(),
        level,
        message,
      });
      if (instance.rendererLogs.length > 500) {
        instance.rendererLogs.shift();
      }
    }
  }

  /**
   * 根据 playerId 添加日志到对应实例
   */
  function addLogByPlayerId(playerId: string, level: string, message: string, timestamp?: number): void {
    const instance = instances.value.find(inst => inst.playerId === playerId);
    if (instance) {
      instance.rendererLogs.push({
        timestamp: timestamp || Date.now(),
        level,
        message,
      });
      if (instance.rendererLogs.length > 500) {
        instance.rendererLogs.shift();
      }
    }
  }

  /**
   * 更新指定实例的过滤状态（通过 playerId 定位）
   */
  function updateFilteredState(playerId: string, filteredState: any): void {
    const instance = instances.value.find(inst => inst.playerId === playerId);
    if (instance) {
      instance.filteredState = filteredState;
    }
  }

  /**
   * 清空所有实例
   */
  function clearAll(): void {
    instances.value = [];
    activeInstanceId.value = '';
  }

  return {
    // State
    instances,
    activeInstanceId,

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
    addClientEvent,
    addRendererEvent,
    addLog,
    addLogByPlayerId,
    updateFilteredState,
    clearAll,
  };
});
