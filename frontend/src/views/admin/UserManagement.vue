<template>
  <div class="user-management">
    <!-- 搜索栏 -->
    <el-card class="search-card" shadow="never">
      <el-form :model="searchForm" inline>
        <el-form-item label="用户名">
          <el-input
            v-model="searchForm.username"
            placeholder="搜索用户名"
            clearable
            @input="handleFilterChange"
          />
        </el-form-item>
        <el-form-item label="角色">
          <el-select
            v-model="searchForm.role"
            placeholder="选择角色"
            clearable
            style="width: 120px"
            @change="handleFilterChange"
          >
            <el-option label="普通用户" value="user" />
            <el-option label="信任用户" value="trusted" />
            <el-option label="管理员" value="admin" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button @click="handleReset">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 用户列表 -->
    <el-card class="user-list" shadow="never">
      <template #header>
        <div class="card-header">
          <span>用户列表 ({{ pagination.total }})</span>
          <el-button type="primary" @click="handleRefresh">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
      </template>

      <el-table :data="displayedUsers" v-loading="loading" stripe>
        <el-table-column prop="user_id" label="ID" width="220" show-overflow-tooltip />
        <el-table-column prop="username" label="用户名" />
        <el-table-column prop="email" label="邮箱" />
        <el-table-column prop="role" label="角色" width="120">
          <template #default="{ row }">
            <el-tag :type="getRoleType(row.role)">
              {{ getRoleText(row.role) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="注册时间" width="180">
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
              @click="handleEditRole(row)"
            >
              修改角色
            </el-button>
            <el-button
              type="danger"
              link
              size="small"
              @click="handleDeleteUser(row)"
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

    <!-- 修改角色对话框 -->
    <el-dialog
      v-model="roleDialog.visible"
      title="修改用户角色"
      width="400px"
    >
      <el-form :model="roleDialog.form" label-width="80px">
        <el-form-item label="用户名">
          <el-input v-model="roleDialog.form.username" disabled />
        </el-form-item>
        <el-form-item label="角色">
          <el-select v-model="roleDialog.form.role" placeholder="选择角色">
            <el-option label="普通用户" value="user" />
            <el-option label="信任用户" value="trusted" />
            <el-option label="管理员" value="admin" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="roleDialog.visible = false">取消</el-button>
        <el-button type="primary" @click="handleSaveRole" :loading="roleDialog.loading">
          保存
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
import type { User, UserRole } from '@/types'

// 搜索表单
const searchForm = reactive({
  username: '',
  role: '' as UserRole | '',
})

// 当前页的用户列表（从后端获取）
const currentPageUsers = ref<User[]>([])
const loading = ref(false)

// 分页
const pagination = reactive({
  page: 1,
  pageSize: 20,
  total: 0,
})

// 角色对话框
const roleDialog = reactive({
  visible: false,
  loading: false,
  form: {
    user_id: '',
    username: '',
    role: 'user' as UserRole,
  },
})

// 计算属性：对当前页数据进行前端过滤
const displayedUsers = computed(() => {
  let result = currentPageUsers.value

  // 前端过滤用户名
  if (searchForm.username) {
    result = result.filter((user: User) =>
      user.username.toLowerCase().includes(searchForm.username.toLowerCase())
    )
  }

  // 前端过滤角色
  if (searchForm.role) {
    result = result.filter((user: User) => user.role === searchForm.role)
  }

  return result
})

// 获取用户列表（后端分页）
const fetchUsers = async () => {
  loading.value = true
  try {
    // 根据当前页和页面大小请求数据
    const usersData = (await adminApi.getUsers({
      skip: (pagination.page - 1) * pagination.pageSize,
      limit: pagination.pageSize,
    })).data

    if (Array.isArray(usersData)) {
      currentPageUsers.value = usersData
      // 如果没有过滤条件，使用返回数据的长度作为总数
      // 实际项目中后端应该返回总数，这里简化处理
      if (!searchForm.username && !searchForm.role) {
        pagination.total = usersData.length < pagination.pageSize
          ? (pagination.page - 1) * pagination.pageSize + usersData.length
          : pagination.page * pagination.pageSize + 1 // 假设还有更多
      }
    } else {
      ElMessage.error('获取用户列表失败')
    }
  } catch (error) {
    console.error('Failed to fetch users:', error)
    ElMessage.error('获取用户列表失败')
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
  searchForm.username = ''
  searchForm.role = ''
  // 仅重置过滤条件，显示当前页全部数据
  pagination.page = 1
}

// 刷新：重新从后端获取数据
const handleRefresh = () => {
  // 重置到第一页并重新获取数据
  pagination.page = 1
  fetchUsers()
}

// 分页大小变化
const handleSizeChange = (size: number) => {
  pagination.pageSize = size
  pagination.page = 1
  fetchUsers()
}

// 页码变化
const handlePageChange = (page: number) => {
  pagination.page = page
  fetchUsers()
}

// 监听分页参数变化
watch(() => pagination.page, () => {
  // 翻页时清除前端过滤条件，以获取新页的完整数据
  if (searchForm.username || searchForm.role) {
    searchForm.username = ''
    searchForm.role = ''
  }
})

// 获取角色类型
const getRoleType = (role: UserRole) => {
  switch (role) {
    case 'admin':
      return 'danger'
    case 'trusted':
      return 'success'
    case 'user':
    default:
      return 'info'
  }
}

// 获取角色文本
const getRoleText = (role: UserRole) => {
  switch (role) {
    case 'admin':
      return '管理员'
    case 'trusted':
      return '信任用户'
    case 'user':
    default:
      return '普通用户'
  }
}

// 格式化日期
const formatDate = (date: string) => {
  return new Date(date).toLocaleString('zh-CN')
}

// 修改角色
const handleEditRole = (user: User) => {
  roleDialog.form.user_id = user.user_id
  roleDialog.form.username = user.username
  roleDialog.form.role = user.role
  roleDialog.visible = true
}

// 保存角色
const handleSaveRole = async () => {
  roleDialog.loading = true
  try {
    // 后端直接返回 User 对象
    const userData = (await adminApi.updateUserRole(
      roleDialog.form.user_id,
      roleDialog.form.role
    )).data

    if (userData && userData.user_id) {
      ElMessage.success('用户角色修改成功')
      roleDialog.visible = false
      fetchUsers() // 刷新列表
    } else {
      ElMessage.error('修改用户角色失败')
    }
  } catch (error) {
    console.error('Failed to update user role:', error)
    ElMessage.error('修改用户角色失败')
  } finally {
    roleDialog.loading = false
  }
}

// 删除用户
const handleDeleteUser = async (user: User) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除用户 "${user.username}" 吗？此操作不可恢复。`,
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )

    // 后端返回 204 No Content，成功则无异常
    await adminApi.deleteUser(user.user_id)

    ElMessage.success('用户删除成功')
    fetchUsers() // 刷新列表
  } catch (error: any) {
    if (error === 'cancel') {
      // 用户取消，不做处理
      return
    }
    console.error('Failed to delete user:', error)
    ElMessage.error('删除用户失败')
  }
}

onMounted(() => {
  fetchUsers()
})
</script>

<style scoped lang="scss">
.user-management {
  .search-card {
    margin-bottom: 24px;
  }

  .user-list {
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
}
</style>
