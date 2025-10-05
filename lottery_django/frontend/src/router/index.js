import { createRouter, createWebHistory } from 'vue-router'
import ChatView from '@/views/chat/ChatView.vue'
import adminRoutes from './admin'
import mobileRoutes from './mobile'

const routes = [
  {
    path: '/',
    name: 'HomePage',
    component: () => import('@/views/HomePage.vue'),
    meta: {
      title: '首页'
    }
  },
  {
    path: '/chat',
    name: 'Chat',
    component: ChatView,
    meta: {
      title: '聊天室',
      requiresAuth: true
    }
  },
  {
    path: '/chat/:roomId',
    name: 'ChatRoom',
    component: ChatView,
    meta: {
      title: '聊天室',
      requiresAuth: true
    }
  },
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/auth/LoginView.vue'),
    meta: {
      title: '登录',
      requiresAuth: false
    }
  },
  // 后台管理路由
  ...adminRoutes,
  // 手机App路由
  ...mobileRoutes,
  {
    path: '/:pathMatch(.*)*',
    name: 'NotFound',
    component: () => import('@/views/error/NotFoundView.vue'),
    meta: {
      title: '页面不存在'
    }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// 路由守卫
router.beforeEach((to, from, next) => {
  // 设置页面标题
  if (to.meta.title) {
    document.title = `${to.meta.title} - 彩票投注系统`
  }
  
  // 检查是否需要认证
  if (to.meta.requiresAuth) {
    const token = localStorage.getItem('token')
    if (!token) {
      // 未登录，跳转到登录页
      next({
        path: '/login',
        query: { redirect: to.fullPath }
      })
      return
    }
  }
  
  // 检查是否需要管理员权限
  if (to.meta.requiresAdmin) {
    const token = localStorage.getItem('token')
    const userInfo = JSON.parse(localStorage.getItem('userInfo') || '{}')
    
    if (!token || !userInfo.is_staff) {
      // 无管理员权限，跳转到手机App首页
      next('/mobile')
      return
    }
  }
  
  // 如果已登录且访问登录页，重定向到首页
  if (to.path === '/login') {
    const token = localStorage.getItem('token')
    if (token) {
      next('/mobile')
      return
    }
  }
  
  // 手机App路由守卫
  if (to.path.startsWith('/mobile')) {
    // 手机App登录页和注册页不需要认证
    if (to.path === '/mobile/login' || to.path === '/mobile/register') {
      next()
      return
    }
    
    // 其他手机App页面需要认证
    const token = localStorage.getItem('token')
    if (!token) {
      next('/mobile/login')
      return
    }
  }
  
  next()
})

export default router
