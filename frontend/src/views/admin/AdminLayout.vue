<template>
  <el-container class="admin-layout">
    <!-- 侧边栏 -->
    <el-aside class="sidebar" width="220px">
      <div class="sidebar-header">
        <router-link to="/" class="logo">
          <img src="@/assets/vue.svg" alt="logo" class="logo-icon" />
          <span class="logo-text">管理后台</span>
        </router-link>
      </div>

      <el-menu
        :default-active="$route.path"
        class="admin-menu"
        router
        background-color="#304156"
        text-color="#bfcbd9"
        active-text-color="#409eff"
      >
        <el-menu-item index="/admin">
          <el-icon><HomeFilled /></el-icon>
          <span>概览</span>
        </el-menu-item>

        <el-menu-item index="/admin/users">
          <el-icon><UserFilled /></el-icon>
          <span>用户管理</span>
        </el-menu-item>

        <el-menu-item index="/admin/games">
          <el-icon><Trophy /></el-icon>
          <span>游戏管理</span>
        </el-menu-item>
      </el-menu>

      <div class="sidebar-footer">
        <router-link to="/" class="back-link">
          <el-icon><ArrowLeft /></el-icon>
          返回前台
        </router-link>
      </div>
    </el-aside>

    <!-- 主内容区 -->
    <el-container class="main-container">
      <!-- 顶部栏 -->
      <el-header class="header" height="64px">
        <div class="header-left">
          <h2 class="page-title">{{ pageTitle }}</h2>
        </div>
        <div class="header-right">
          <el-dropdown @command="handleCommand">
            <span class="user-info">
              <el-avatar :size="32" :icon="UserFilled" />
              <span class="username">{{ authStore.user?.username }}</span>
              <el-icon><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">
                  <el-icon><User /></el-icon>
                  个人中心
                </el-dropdown-item>
                <el-dropdown-item divided command="logout">
                  <el-icon><SwitchButton /></el-icon>
                  退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <!-- 内容区 -->
      <el-main class="main-content">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  HomeFilled,
  UserFilled,
  User,
  Trophy,
  ArrowDown,
  ArrowLeft,
  SwitchButton,
} from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

// 页面标题
const pageTitle = computed(() => {
  switch (route.path) {
    case '/admin':
      return '管理概览'
    case '/admin/users':
      return '用户管理'
    case '/admin/games':
      return '游戏管理'
    default:
      return '管理后台'
  }
})

// 处理下拉菜单命令
const handleCommand = async (command: string) => {
  switch (command) {
    case 'profile':
      router.push('/profile')
      break
    case 'logout':
      try {
        await ElMessageBox.confirm('确定要退出登录吗？', '提示', {
          confirmButtonText: '确定',
          cancelButtonText: '取消',
          type: 'warning',
        })
        authStore.logout()
        ElMessage.success('已退出登录')
        router.push('/')
      } catch {
        // 用户取消
      }
      break
  }
}
</script>

<style scoped lang="scss">
.admin-layout {
  min-height: 100vh;
}

.sidebar {
  background-color: #304156;
  display: flex;
  flex-direction: column;

  .sidebar-header {
    padding: 16px 20px;
    border-bottom: 1px solid #1f2d3d;

    .logo {
      display: flex;
      align-items: center;
      gap: 10px;
      text-decoration: none;

      .logo-icon {
        width: 32px;
        height: 32px;
      }

      .logo-text {
        font-size: 18px;
        font-weight: 600;
        color: #fff;
      }
    }
  }

  .admin-menu {
    flex: 1;
    border-right: none;

    :deep(.el-menu-item) {
      height: 50px;
      line-height: 50px;

      &:hover {
        background-color: #263445 !important;
      }

      &.is-active {
        background-color: #263445 !important;
      }
    }
  }

  .sidebar-footer {
    padding: 16px 20px;
    border-top: 1px solid #1f2d3d;

    .back-link {
      display: flex;
      align-items: center;
      gap: 8px;
      color: #bfcbd9;
      text-decoration: none;
      font-size: 14px;
      transition: color 0.3s;

      &:hover {
        color: #409eff;
      }
    }
  }
}

.main-container {
  background-color: #f0f2f5;
}

.header {
  background-color: #fff;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.08);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;

  .page-title {
    margin: 0;
    font-size: 20px;
    font-weight: 600;
    color: #303133;
  }

  .user-info {
    display: flex;
    align-items: center;
    gap: 8px;
    cursor: pointer;
    padding: 4px 8px;
    border-radius: 4px;
    transition: background-color 0.3s;

    &:hover {
      background-color: #f5f7fa;
    }

    .username {
      font-size: 14px;
      color: #606266;
    }
  }
}

.main-content {
  padding: 24px;
  overflow-y: auto;
}
</style>
