import { defineStore } from 'pinia';
import { ref, computed } from 'vue';
import type { PanelType } from '@/types';

export const useUIStore = defineStore('ui', () => {
  // 当前左侧面板显示的内容类型
  const activePanel = ref<PanelType>('renderer');
  
  // 面板展开状态
  const leftExpanded = ref(true);
  const rightExpanded = ref(false);
  
  // 计算属性：左侧面板宽度
  const leftPanelWidth = computed(() => {
    if (leftExpanded.value && rightExpanded.value) {
      return '50%';
    } else if (leftExpanded.value && !rightExpanded.value) {
      return '66.67%';
    } else if (!leftExpanded.value && rightExpanded.value) {
      return '33.33%';
    }
    return '66.67%';
  });
  
  // 计算属性：右侧面板宽度
  const rightPanelWidth = computed(() => {
    if (leftExpanded.value && rightExpanded.value) {
      return '50%';
    } else if (leftExpanded.value && !rightExpanded.value) {
      return '33.33%';
    } else if (!leftExpanded.value && rightExpanded.value) {
      return '66.67%';
    }
    return '33.33%';
  });
  
  // 切换左侧面板内容
  function switchPanel(panel: PanelType) {
    activePanel.value = panel;
  }
  
  // 展开左侧面板
  function expandLeft() {
    leftExpanded.value = true;
    rightExpanded.value = false;
  }
  
  // 展开右侧面板
  function expandRight() {
    leftExpanded.value = false;
    rightExpanded.value = true;
  }
  
  // 切换左侧面板展开状态
  function toggleLeft() {
    if (leftExpanded.value) {
      expandRight();
    } else {
      expandLeft();
    }
  }
  
  // 切换右侧面板展开状态
  function toggleRight() {
    if (rightExpanded.value) {
      expandLeft();
    } else {
      expandRight();
    }
  }

  return {
    activePanel,
    leftExpanded,
    rightExpanded,
    leftPanelWidth,
    rightPanelWidth,
    switchPanel,
    expandLeft,
    expandRight,
    toggleLeft,
    toggleRight
  };
});
