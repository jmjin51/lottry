import { createRouter, createWebHistory } from 'vue-router'

// 手机App路由配置
const routes = [
  {
    path: '/mobile',
    component: () => import('@/views/mobile/MobileLayout.vue'),
    children: [
      {
        path: '',
        name: 'MobileLayout',
        redirect: '/mobile/home'
      },
      {
        path: 'home',
        name: 'MobileHome',
        component: () => import('@/views/mobile/HomeView.vue'),
        meta: { title: '首页', icon: 'HomeFilled' }
      },
      {
        path: 'lottery',
        name: 'MobileLottery',
        component: () => import('@/views/mobile/LotteryView.vue'),
        meta: { title: '彩票', icon: 'Trophy' }
      },
      {
        path: 'betting',
        name: 'MobileBetting',
        component: () => import('@/views/mobile/BettingView.vue'),
        meta: { title: '投注', icon: 'Money' }
      },
      {
        path: 'chat',
        name: 'MobileChat',
        component: () => import('@/views/mobile/ChatView.vue'),
        meta: { title: '聊天', icon: 'ChatDotRound' }
      },
      {
        path: 'profile',
        name: 'MobileProfile',
        component: () => import('@/views/mobile/ProfileView.vue'),
        meta: { title: '我的', icon: 'User' }
      }
    ]
  },
  {
    path: '/mobile/login',
    name: 'MobileLogin',
    component: () => import('@/views/mobile/LoginView.vue'),
    meta: { title: '登录' }
  },
  {
    path: '/mobile/register',
    name: 'MobileRegister',
    component: () => import('@/views/mobile/RegisterView.vue'),
    meta: { title: '注册' }
  }
]

export default routes
