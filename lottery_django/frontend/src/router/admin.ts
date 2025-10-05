import { RouteRecordRaw } from 'vue-router'

const adminRoutes: RouteRecordRaw[] = [
  {
    path: '/admin',
    component: () => import('@/views/admin/AdminLayout.vue'),
    meta: {
      requiresAuth: true,
      requiresAdmin: true,
      title: '后台管理'
    },
    children: [
      {
        path: '',
        redirect: '/admin/dashboard'
      },
      {
        path: 'dashboard',
        name: 'AdminDashboard',
        component: () => import('@/views/admin/DashboardView.vue'),
        meta: {
          title: '仪表板',
          icon: 'Dashboard',
          keepAlive: true
        }
      },
      {
        path: 'users',
        name: 'AdminUsers',
        component: () => import('@/views/admin/UsersView.vue'),
        meta: {
          title: '用户管理',
          icon: 'User',
          keepAlive: true
        }
      },
      {
        path: 'admin-users',
        name: 'AdminUsersManagement',
        component: () => import('@/views/admin/AdminUsersView.vue'),
        meta: {
          title: '管理员管理',
          icon: 'UserFilled',
          keepAlive: true
        }
      },
      {
        path: 'group-buying',
        name: 'AdminGroupBuying',
        component: () => import('@/views/admin/GroupBuyingView.vue'),
        meta: {
          title: '合买管理',
          icon: 'ShoppingCart',
          keepAlive: true
        }
      },
      {
        path: 'stores',
        name: 'AdminStores',
        component: () => import('@/views/admin/StoresView.vue'),
        meta: {
          title: '店铺管理',
          icon: 'Shop',
          keepAlive: true
        }
      },
      {
        path: 'store-staff',
        name: 'AdminStoreStaff',
        component: () => import('@/views/admin/StoreStaffView.vue'),
        meta: {
          title: '员工管理',
          icon: 'User',
          keepAlive: true
        }
      },
      {
        path: 'logs',
        name: 'AdminLogs',
        component: () => import('@/views/admin/LogsView.vue'),
        meta: {
          title: '操作日志',
          icon: 'Document',
          keepAlive: true
        }
      },
      {
        path: 'notifications',
        name: 'AdminNotifications',
        component: () => import('@/views/admin/NotificationsView.vue'),
        meta: {
          title: '通知管理',
          icon: 'Bell',
          keepAlive: true
        }
      },
      {
        path: 'configs',
        name: 'AdminConfigs',
        component: () => import('@/views/admin/ConfigsView.vue'),
        meta: {
          title: '系统设置',
          icon: 'Setting',
          keepAlive: true
        }
      },
      {
        path: 'permissions',
        name: 'AdminPermissions',
        component: () => import('@/views/admin/PermissionsView.vue'),
        meta: {
          title: '权限管理',
          icon: 'Lock',
          keepAlive: true
        }
      },
      {
        path: 'menus',
        name: 'AdminMenus',
        component: () => import('@/views/admin/MenusView.vue'),
        meta: {
          title: '菜单管理',
          icon: 'Menu',
          keepAlive: true
        }
      },
      {
        path: 'system-management',
        name: 'AdminSystemManagement',
        component: () => import('@/views/admin/SystemManagementView.vue'),
        meta: {
          title: '系统管理',
          icon: 'Tools',
          keepAlive: true
        }
      },
      {
        path: 'sms-management',
        name: 'AdminSMSManagement',
        component: () => import('@/views/admin/SMSManagementView.vue'),
        meta: {
          title: '短信管理',
          icon: 'Message',
          keepAlive: true
        }
      },
      {
        path: 'bets',
        name: 'AdminBets',
        component: () => import('@/views/admin/BetsView.vue'),
        meta: {
          title: '投注管理',
          icon: 'Coin',
          keepAlive: true
        }
      },
      {
        path: 'payments',
        name: 'AdminPayments',
        component: () => import('@/views/admin/PaymentsView.vue'),
        meta: {
          title: '支付管理',
          icon: 'CreditCard',
          keepAlive: true
        }
      },
      {
        path: 'profile',
        name: 'AdminProfile',
        component: () => import('@/views/admin/ProfileView.vue'),
        meta: {
          title: '个人资料',
          icon: 'User',
          hideInMenu: true
        }
      },
      {
        path: 'settings',
        name: 'AdminSettings',
        component: () => import('@/views/admin/SettingsView.vue'),
        meta: {
          title: '个人设置',
          icon: 'Setting',
          hideInMenu: true
        }
      },
      // 用户管理路由（整合会员功能）
      {
        path: 'user-groups',
        name: 'AdminUserGroups',
        component: () => import('@/views/admin/UserGroupsView.vue'),
        meta: {
          title: '用户分组管理',
          breadcrumb: ['admin', 'user-groups']
        }
      },
      {
        path: 'user-balances',
        name: 'AdminUserBalances',
        component: () => import('@/views/admin/UserBalancesView.vue'),
        meta: {
          title: '用户余额管理',
          breadcrumb: ['admin', 'user-balances']
        }
      },
      {
        path: 'user-points',
        name: 'AdminUserPoints',
        component: () => import('@/views/admin/UserPointsView.vue'),
        meta: {
          title: '用户积分管理',
          breadcrumb: ['admin', 'user-points']
        }
      },
      {
        path: 'user-details',
        name: 'AdminUserDetails',
        component: () => import('@/views/admin/UserDetailsView.vue'),
        meta: {
          title: '用户详情管理',
          breadcrumb: ['admin', 'user-details']
        }
      },
      {
        path: 'user-logs',
        name: 'AdminUserLogs',
        component: () => import('@/views/admin/UserLogsView.vue'),
        meta: {
          title: '用户日志管理',
          breadcrumb: ['admin', 'user-logs']
        }
      },
      {
        path: 'user-withdraws',
        name: 'AdminUserWithdraws',
        component: () => import('@/views/admin/UserWithdrawsView.vue'),
        meta: {
          title: '用户提现管理',
          breadcrumb: ['admin', 'user-withdraws']
        }
      }
    ]
  }
]

export default adminRoutes
