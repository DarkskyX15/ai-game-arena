<template>
  <div class="security-confirm-overlay" v-if="visible">
    <div class="overlay-content">
      <el-card class="confirm-card" shadow="always">
        <div class="confirm-header">
          <el-icon class="warning-icon" :size="48" color="#e6a23c">
            <WarningFilled />
          </el-icon>
          <h2 class="confirm-title">安全警告</h2>
        </div>

        <div class="confirm-body">
          <p class="warning-text">
            即将从服务器加载游戏渲染器
          </p>
          <p class="warning-subtext">
            该代码可能包含恶意内容，请确保您信任游戏来源
          </p>

          <div class="game-info">
            <div class="info-item">
              <span class="label">游戏类型:</span>
              <span class="value">{{ gameType }}</span>
            </div>
            <div class="info-item">
              <span class="label">来源:</span>
              <span class="value">{{ currentHost }}</span>
            </div>
          </div>
        </div>

        <div class="confirm-footer">
          <el-button @click="handleCancel">
            返回大厅
          </el-button>
          <el-button type="primary" @click="handleConfirm">
            确认加载
          </el-button>
        </div>
      </el-card>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { WarningFilled } from '@element-plus/icons-vue'

interface Props {
  gameType: string
  visible: boolean
}

const props = defineProps<Props>()

const emit = defineEmits<{
  confirm: []
  cancel: []
}>()

const currentHost = computed(() => {
  return window.location.host
})

function handleConfirm() {
  emit('confirm')
}

function handleCancel() {
  emit('cancel')
}
</script>

<style scoped lang="scss">
.security-confirm-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.7);
  backdrop-filter: blur(4px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 9999;
  animation: fadeIn 0.3s ease;
}

.overlay-content {
  width: 100%;
  max-width: 480px;
  padding: 20px;
}

.confirm-card {
  border-radius: 12px;
  overflow: hidden;
}

.confirm-header {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 24px 24px 16px;
  background: linear-gradient(135deg, #fef7e6 0%, #fff 100%);

  .warning-icon {
    margin-bottom: 16px;
    animation: shake 0.5s ease;
  }

  .confirm-title {
    margin: 0;
    font-size: 24px;
    color: #303133;
    font-weight: 600;
  }
}

.confirm-body {
  padding: 24px;

  .warning-text {
    margin: 0 0 12px;
    font-size: 18px;
    color: #303133;
    text-align: center;
    font-weight: 500;
  }

  .warning-subtext {
    margin: 0 0 24px;
    font-size: 14px;
    color: #606266;
    text-align: center;
    line-height: 1.6;
  }

  .game-info {
    background: #f5f7fa;
    border-radius: 8px;
    padding: 16px;

    .info-item {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 8px 0;

      &:not(:last-child) {
        border-bottom: 1px solid #e4e7ed;
      }

      .label {
        font-size: 14px;
        color: #606266;
      }

      .value {
        font-size: 14px;
        color: #303133;
        font-weight: 500;
      }
    }
  }
}

.confirm-footer {
  display: flex;
  justify-content: center;
  gap: 12px;
  padding: 16px 24px 24px;

  .el-button {
    min-width: 100px;
  }
}

@keyframes fadeIn {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}

@keyframes shake {
  0%, 100% {
    transform: rotate(0deg);
  }
  25% {
    transform: rotate(-10deg);
  }
  75% {
    transform: rotate(10deg);
  }
}
</style>
