<template>
  <el-container class="main-layout">
    <!-- 顶部导航栏 -->
    <el-header class="header" height="64px">
      <div class="header-content">
        <!-- Logo -->
        <router-link to="/" class="logo">
          <img src="@/assets/vue.svg" alt="logo" class="logo-icon" />
          <span class="logo-text">AI Game Arena</span>
        </router-link>

        <!-- 导航菜单 -->
        <nav class="nav-menu">
          <router-link to="/" class="nav-item" :class="{ active: $route.path === '/' }">
            首页
          </router-link>
          <router-link to="/lobby" class="nav-item" :class="{ active: $route.path === '/lobby' }">
            游戏大厅
          </router-link>
          <router-link
            v-if="authStore.isLoggedIn && authStore.isTrusted"
            to="/game/create"
            class="nav-item"
            :class="{ active: $route.path === '/game/create' }"
          >
            创建游戏
          </router-link>
        </nav>

        <!-- 右侧用户区域 -->
        <div class="user-area">
          <template v-if="authStore.isLoggedIn">
            <!-- 管理员入口 -->
            <router-link
              v-if="authStore.isAdmin"
              to="/admin"
              class="admin-link"
            >
              <el-icon><Setting /></el-icon>
              管理后台
            </router-link>

            <!-- 用户下拉菜单 -->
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
          </template>

          <!-- 未登录状态 -->
          <template v-else>
            <router-link to="/login">
              <el-button type="primary">登录</el-button>
            </router-link>
            <router-link to="/register">
              <el-button>注册</el-button>
            </router-link>
          </template>
        </div>
      </div>
    </el-header>

    <!-- 主内容区域 -->
    <el-main class="main-content">
      <slot />
    </el-main>

    <!-- 页脚 -->
    <el-footer class="footer" height="48px">
      <div class="footer-content">
        <span>AI Game Arena &copy; 2026</span>
      </div>
    </el-footer>
  </el-container>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  User,
  UserFilled,
  ArrowDown,
  Setting,
  SwitchButton,
} from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const authStore = useAuthStore()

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
.main-layout {
  min-height: 100vh;
}

.header {
  background-color: #fff;
  border-bottom: 1px solid #e4e7ed;
  padding: 0;
  position: sticky;
  top: 0;
  z-index: 100;
}

.header-content {
  max-width: 1400px;
  margin: 0 auto;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
}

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
    font-size: 20px;
    font-weight: 600;
    color: #303133;
  }
}

.nav-menu {
  display: flex;
  gap: 8px;
  flex: 1;
  margin-left: 40px;

  .nav-item {
    padding: 8px 16px;
    text-decoration: none;
    color: #606266;
    border-radius: 4px;
    transition: all 0.3s;

    &:hover {
      color: #409eff;
      background-color: #f5f7fa;
    }

    &.active {
      color: #409eff;
      background-color: #ecf5ff;
    }
  }
}

.user-area {
  display: flex;
  align-items: center;
  gap: 12px;

  .admin-link {
    display: flex;
    align-items: center;
    gap: 4px;
    color: #606266;
    text-decoration: none;
    padding: 6px 12px;
    border-radius: 4px;
    transition: all 0.3s;

    &:hover {
      color: #409eff;
      background-color: #f5f7fa;
    }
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
      max-width: 100px;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
  }
}

.main-content {
  max-width: 1400px;
  margin: 0 auto;
  width: 100%;
  padding: 20px;
  min-height: calc(100vh - 112px);
}

.footer {
  background-color: #f5f7fa;
  border-top: 1px solid #e4e7ed;
  padding: 0;
}

.footer-content {
  max-width: 1400px;
  margin: 0 auto;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #909399;
  font-size: 14px;
}

// 响应式
@media (max-width: 768px) {
  .nav-menu {
    display: none;
  }

  .user-area {
    .username {
      display: none;
    }
  }
}
</style>
