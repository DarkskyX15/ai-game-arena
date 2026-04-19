<template>
  <Transition name="pie-fade">
    <div class="pie-menu" v-if="visible" :style="positionStyle">
      <!-- 圆环容器：外径圆形 + overflow:hidden -->
      <div class="pie-ring-container">
        <!-- 动态旋转的扇形 -->
        <div class="pie-sector" :style="sectorStyle"></div>
        <!-- 中心空洞 -->
        <div class="pie-hole"></div>
      </div>

      <!-- 四个方向的选项 -->
      <div class="pie-item top" :class="{ active: activeItem === 'top' }">
        <span class="pie-label">重载开发服务器</span>
      </div>
      <div class="pie-item bottom" :class="{ active: activeItem === 'bottom' }">
        <span class="pie-label">切换左侧面板</span>
      </div>
      <div class="pie-item left" :class="{ active: activeItem === 'left' }">
        <span class="pie-label">展开右侧面板</span>
      </div>
      <div class="pie-item right" :class="{ active: activeItem === 'right' }">
        <span class="pie-label">收起右侧面板</span>
      </div>
    </div>
  </Transition>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue';
import { useUIStore } from '@/stores/ui';

const uiStore = useUIStore();

const visible = ref(false);
const position = ref({ x: 0, y: 0 });
const activeItem = ref<string | null>(null);
const currentAngle = ref(0);

const positionStyle = computed(() => ({
  left: `${position.value.x}px`,
  top: `${position.value.y}px`,
}));

// 扇形旋转角度（跟随鼠标）
const sectorStyle = computed(() => ({
  transform: `rotate(${currentAngle.value + 45}deg)`,
  opacity: activeItem.value ? 1.0 : 0.0,
}));

// 鼠标中键按下
function onMouseDown(e: MouseEvent) {
  if (e.button === 1) {
    e.preventDefault();
    visible.value = true;
    position.value = { x: e.clientX, y: e.clientY };
    activeItem.value = null;
    currentAngle.value = 0;
  }
}

// 鼠标中键释放
function onMouseUp(e: MouseEvent) {
  if (e.button === 1 && visible.value) {
    executeAction();
    visible.value = false;
    activeItem.value = null;
  }
}

// 执行选中操作
function executeAction() {
  switch (activeItem.value) {
    case 'top':
      // TODO: 预留功能接口
      onTopAction();
      break;
    case 'bottom':
      // 切换 Renderer/Visualizer
      toggleContent();
      break;
    case 'left':
      uiStore.expandRight();
      break;
    case 'right':
      uiStore.expandLeft();
      break;
  }
}

// 预留：top 方向功能接口
function onTopAction() {
  // 后续功能扩展使用
  console.log('Top action triggered - reserved for future use');
}

// 切换 Renderer/Visualizer 内容
function toggleContent() {
  if (uiStore.activePanel === 'renderer') {
    uiStore.switchPanel('visualizer');
  } else {
    uiStore.switchPanel('renderer');
  }
}

// 鼠标移动检测角度
function onMouseMove(e: MouseEvent) {
  if (!visible.value) return;

  const dx = e.clientX - position.value.x;
  const dy = e.clientY - position.value.y;
  const distance = Math.sqrt(dx * dx + dy * dy);

  // 如果距离中心太近，不选中任何项
  if (distance < 30) {
    activeItem.value = null;
    return;
  }

  const angle = Math.atan2(dy, dx) * (180 / Math.PI);
  const normalizedAngle = (angle + 360) % 360;

  // 更新扇形旋转角度（让扇形中心对准鼠标方向）
  currentAngle.value = normalizedAngle;

  // 判断扇形区域（每个扇形90度）
  if (normalizedAngle >= 225 && normalizedAngle < 315) {
    activeItem.value = 'top';
  } else if (normalizedAngle >= 315 || normalizedAngle < 45) {
    activeItem.value = 'right';
  } else if (normalizedAngle >= 45 && normalizedAngle < 135) {
    activeItem.value = 'bottom';
  } else {
    activeItem.value = 'left';
  }
}

// 禁用中键默认行为（滚动）
function onContextMenu(e: MouseEvent) {
  if (e.button === 1) {
    e.preventDefault();
  }
}

onMounted(() => {
  window.addEventListener('mousedown', onMouseDown);
  window.addEventListener('mouseup', onMouseUp);
  window.addEventListener('mousemove', onMouseMove);
  window.addEventListener('contextmenu', onContextMenu);
});

onUnmounted(() => {
  window.removeEventListener('mousedown', onMouseDown);
  window.removeEventListener('mouseup', onMouseUp);
  window.removeEventListener('mousemove', onMouseMove);
  window.removeEventListener('contextmenu', onContextMenu);
});
</script>

<style scoped>
.pie-menu {
  position: fixed;
  width: 320px;
  height: 320px;
  transform: translate(-50%, -50%);
  pointer-events: none;
  z-index: 512;
}

/* 圆环容器 */
.pie-ring-container {
  position: absolute;
  top: 50%;
  left: 50%;
  width: 60px;
  height: 60px;
  transform: translate(-50%, -50%);
  border-radius: 50%;
  overflow: hidden;
  background-color: var(--color-border-default);
  z-index: 1;
}

/* 动态扇形 */
.pie-sector {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: conic-gradient(
    from 0deg,
    var(--color-primary) 0deg,
    var(--color-primary) 90deg,
    transparent 90deg
  );
  transition: opacity var(--duration-fast);
}

/* 中心空洞 */
.pie-hole {
  position: absolute;
  top: 50%;
  left: 50%;
  width: 40px;
  height: 40px;
  transform: translate(-50%, -50%);
  border-radius: 50%;
  background: var(--color-bg-base);
  z-index: 2;
}

/* 选项 */
.pie-item {
  position: absolute;
  padding: var(--space-sm) var(--space-md);
  background: var(--color-bg-card);
  border: 1px solid var(--color-border-default);
  border-radius: var(--radius-sm);
  font-size: var(--font-size-sm);
  white-space: nowrap;
  color: var(--color-text-primary);
  transition: background-color var(--duration-fast) ease;
  z-index: 3;
}

.pie-item.top {
  top: 60px;
  left: 50%;
  transform: translateX(-50%);
}

.pie-item.bottom {
  bottom: 60px;
  left: 50%;
  transform: translateX(-50%);
}

.pie-item.left {
  left: 0;
  top: 50%;
  transform: translateY(-50%);
}

.pie-item.right {
  right: 0;
  top: 50%;
  transform: translateY(-50%);
}

.pie-item.active {
  background: var(--color-primary);
  border-color: var(--color-primary);
  color: var(--color-text-inverse);
}

/* 菜单显示/隐藏动画 */
.pie-fade-enter-active,
.pie-fade-leave-active {
  transition: all var(--duration-normal) ease;
}

.pie-fade-enter-from,
.pie-fade-leave-to {
  opacity: 0;
  transform: translate(-50%, -50%) scale(0.8);
}

.pie-fade-enter-from .pie-item,
.pie-fade-leave-to .pie-item {
  opacity: 0;
  transform: scale(0.5);
}

.pie-fade-enter-from .pie-item.top,
.pie-fade-leave-to .pie-item.top {
  transform: translateX(-50%) scale(0.5) translateY(-20px);
}

.pie-fade-enter-from .pie-item.bottom,
.pie-fade-leave-to .pie-item.bottom {
  transform: translateX(-50%) scale(0.5) translateY(20px);
}

.pie-fade-enter-from .pie-item.left,
.pie-fade-leave-to .pie-item.left {
  transform: translateY(-50%) scale(0.5) translateX(-20px);
}

.pie-fade-enter-from .pie-item.right,
.pie-fade-leave-to .pie-item.right {
  transform: translateY(-50%) scale(0.5) translateX(20px);
}

/* 菜单显示后的选项动画 */
.pie-fade-enter-active .pie-item {
  transition: all var(--duration-normal) ease;
}

</style>
