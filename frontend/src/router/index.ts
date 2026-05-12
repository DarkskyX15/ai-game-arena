import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'Home',
      component: () => import('@/views/Home.vue'),
    },
    {
      path: '/lobby',
      name: 'Lobby',
      component: () => import('@/views/lobby/Lobby.vue'),
    },
    {
      path: '/login',
      name: 'Login',
      component: () => import('@/views/auth/Login.vue'),
      meta: { public: true, guestOnly: true },
    },
    {
      path: '/register',
      name: 'Register',
      component: () => import('@/views/auth/Register.vue'),
      meta: { public: true, guestOnly: true },
    },
    {
      path: '/profile',
      name: 'Profile',
      component: () => import('@/views/auth/Profile.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/game/create',
      name: 'CreateGame',
      component: () => import('@/views/lobby/CreateGame.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/game/:id',
      name: 'GameDetail',
      component: () => import('@/views/lobby/GameDetail.vue'),
    },
    {
      path: '/room/:id',
      name: 'GameRoom',
      component: () => import('@/views/game/GameRoom.vue'),
      meta: { requiresAuth: true, mode: 'play', fullscreen: true },
    },
    {
      path: '/watch/:id',
      name: 'GameWatch',
      component: () => import('@/views/game/GameRoom.vue'),
      meta: { requiresAuth: true, mode: 'watch', fullscreen: true },
    },
    {
      path: '/admin',
      component: () => import('@/views/admin/AdminLayout.vue'),
      meta: { requiresAuth: true, requiresAdmin: true },
      children: [
        {
          path: '',
          name: 'AdminDashboard',
          component: () => import('@/views/admin/AdminDashboard.vue'),
        },
        {
          path: 'users',
          name: 'UserManagement',
          component: () => import('@/views/admin/UserManagement.vue'),
        },
        {
          path: 'games',
          name: 'GameManagement',
          component: () => import('@/views/admin/GameManagement.vue'),
        },
      ],
    },
    {
      path: '/:pathMatch(.*)*',
      name: 'NotFound',
      component: () => import('@/views/error/404.vue'),
    },
  ],
})

// 路由守卫
router.beforeEach(async (to, _from, next) => {
  const authStore = useAuthStore()
  const isLoggedIn = authStore.isLoggedIn

  // 如果有 token 但没有用户信息，尝试获取用户信息
  if (isLoggedIn && !authStore.user) {
    await authStore.fetchProfile()
  }

  // 需要登录的页面
  if (to.meta.requiresAuth && !authStore.isLoggedIn) {
    next('/login')
    return
  }

  // 需要管理员权限的页面
  if (to.meta.requiresAdmin && !authStore.isAdmin) {
    next('/')
    return
  }

  // 仅限未登录用户访问的页面（登录、注册）
  if (to.meta.guestOnly && authStore.isLoggedIn) {
    next('/')
    return
  }

  next()
})

export default router
