import { defineStore } from 'pinia'
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/utils/api'

export const useAdminStore = defineStore('admin', () => {
  // 状态
  const dashboardData = ref(null)
  const adminUsers = ref([])
  const users = ref([])
  const groupBuyings = ref([])
  const logs = ref([])
  const notifications = ref([])
  const systemConfigs = ref([])
  const permissions = ref([])
  const menus = ref([])

  // 仪表板数据
  const getDashboardData = async () => {
    try {
      const response = await api.get('/api/admin/dashboard/data/')
      dashboardData.value = response.data.data
      return response.data
    } catch (error) {
      console.error('获取仪表板数据失败:', error)
      throw error
    }
  }

  // 管理员管理
  const getAdminUsers = async (params = {}) => {
    try {
      const response = await api.get('/api/admin/users/', { params })
      adminUsers.value = response.data.data.admin_users
      return response.data
    } catch (error) {
      console.error('获取管理员列表失败:', error)
      throw error
    }
  }

  const createAdminUser = async (data: any) => {
    try {
      const response = await api.post('/api/admin/users/create/', data)
      ElMessage.success('管理员创建成功')
      return response.data
    } catch (error) {
      console.error('创建管理员失败:', error)
      throw error
    }
  }

  const updateAdminUser = async (id: number, data: any) => {
    try {
      const response = await api.put(`/api/admin/users/${id}/update/`, data)
      ElMessage.success('管理员更新成功')
      return response.data
    } catch (error) {
      console.error('更新管理员失败:', error)
      throw error
    }
  }

  // 用户管理
  const getUsers = async (params = {}) => {
    try {
      const response = await api.get('/api/admin/users-management/', { params })
      users.value = response.data.data.users
      return response.data
    } catch (error) {
      console.error('获取用户列表失败:', error)
      throw error
    }
  }

  // 系统管理
  const getSystemConfigs = async (params = {}) => {
    try {
      const response = await api.get('/api/system/', { params })
      systemConfigs.value = response.data.data.configs
      return response.data
    } catch (error) {
      console.error('获取系统配置失败:', error)
      throw error
    }
  }

  const updateSystemConfig = async (id: number, data: any) => {
    try {
      const response = await api.put(`/api/system/configs/${id}/update/`, data)
      ElMessage.success('系统配置更新成功')
      return response.data
    } catch (error) {
      console.error('更新系统配置失败:', error)
      throw error
    }
  }

  // 短信管理
  const getSMSConfigs = async (params = {}) => {
    try {
      const response = await api.get('/api/sms/configs/', { params })
      return response.data
    } catch (error) {
      console.error('获取短信配置失败:', error)
      throw error
    }
  }

  const getSMSTemplates = async (params = {}) => {
    try {
      const response = await api.get('/api/sms/templates/', { params })
      return response.data
    } catch (error) {
      console.error('获取短信模板失败:', error)
      throw error
    }
  }

  const sendSMS = async (data: any) => {
    try {
      const response = await api.post('/api/sms/send/', data)
      ElMessage.success('短信发送成功')
      return response.data
    } catch (error) {
      console.error('发送短信失败:', error)
      throw error
    }
  }

  const createUser = async (data: any) => {
    try {
      const response = await api.post('/admin/users-management/', data)
      ElMessage.success('用户创建成功')
      return response
    } catch (error) {
      console.error('创建用户失败:', error)
      throw error
    }
  }

  const updateUser = async (id: number, data: any) => {
    try {
      const response = await api.put(`/admin/users-management/${id}/`, data)
      ElMessage.success('用户更新成功')
      return response
    } catch (error) {
      console.error('更新用户失败:', error)
      throw error
    }
  }

  const deleteUser = async (id: number) => {
    try {
      const response = await api.delete(`/admin/users-management/${id}/`)
      ElMessage.success('用户删除成功')
      return response
    } catch (error) {
      console.error('删除用户失败:', error)
      throw error
    }
  }

  // 合买管理
  const getGroupBuyings = async (params = {}) => {
    try {
      const response = await api.get('/admin/group-buying/', { params })
      groupBuyings.value = response.data.group_buyings
      return response
    } catch (error) {
      console.error('获取合买列表失败:', error)
      throw error
    }
  }

  const cancelGroupBuying = async (id: string, reason = '') => {
    try {
      const response = await api.post(`/admin/group-buying/${id}/cancel/`, { reason })
      ElMessage.success('合买取消成功')
      return response
    } catch (error) {
      console.error('取消合买失败:', error)
      throw error
    }
  }

  // 操作日志
  const getLogs = async (params = {}) => {
    try {
      const response = await api.get('/admin/logs/', { params })
      logs.value = response.data.logs
      return response
    } catch (error) {
      console.error('获取操作日志失败:', error)
      throw error
    }
  }

  // 通知管理
  const getNotifications = async (params = {}) => {
    try {
      const response = await api.get('/admin/notifications/', { params })
      notifications.value = response.data.notifications
      return response
    } catch (error) {
      console.error('获取通知列表失败:', error)
      throw error
    }
  }

  const markNotificationRead = async (id: number) => {
    try {
      const response = await api.post(`/admin/notifications/${id}/read/`)
      return response
    } catch (error) {
      console.error('标记通知已读失败:', error)
      throw error
    }
  }

  const createNotification = async (data: any) => {
    try {
      const response = await api.post('/admin/notifications/', data)
      ElMessage.success('通知创建成功')
      return response
    } catch (error) {
      console.error('创建通知失败:', error)
      throw error
    }
  }

  // 系统配置 (중복 제거됨)

  // 权限管理
  const getPermissions = async () => {
    try {
      const response = await api.get('/admin/permissions/')
      permissions.value = response.data
      return response
    } catch (error) {
      console.error('获取权限列表失败:', error)
      throw error
    }
  }

  // 菜单管理
  const getMenus = async () => {
    try {
      const response = await api.get('/admin/menus/')
      menus.value = response.data
      return response
    } catch (error) {
      console.error('获取菜单列表失败:', error)
      throw error
    }
  }

  // 统计方法
  const getStats = async () => {
    try {
      const [dashboardRes, usersRes, groupBuyingsRes] = await Promise.all([
        getDashboardData(),
        getUsers({ size: 1 }),
        getGroupBuyings({ size: 1 })
      ])
      
      return {
        dashboard: dashboardRes.data,
        users: usersRes.data,
        groupBuyings: groupBuyingsRes.data
      }
    } catch (error) {
      console.error('获取统计数据失败:', error)
      throw error
    }
  }

  // 批量操作
  const batchUpdateUsers = async (userIds: number[], data: any) => {
    try {
      const promises = userIds.map(id => updateUser(id, data))
      await Promise.all(promises)
      ElMessage.success('批量更新成功')
    } catch (error) {
      console.error('批量更新失败:', error)
      throw error
    }
  }

  const batchDeleteUsers = async (userIds: number[]) => {
    try {
      const promises = userIds.map(id => deleteUser(id))
      await Promise.all(promises)
      ElMessage.success('批量删除成功')
    } catch (error) {
      console.error('批量删除失败:', error)
      throw error
    }
  }

  // 导出功能
  const exportUsers = async (params = {}) => {
    try {
      const response = await api.get('/admin/users-management/export/', {
        params,
        responseType: 'blob'
      })
      
      // 创建下载链接
      const blob = new Blob([response.data])
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `users_${new Date().getTime()}.xlsx`
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      window.URL.revokeObjectURL(url)
      
      ElMessage.success('用户数据导出成功')
      return response
    } catch (error) {
      console.error('导出用户数据失败:', error)
      throw error
    }
  }

  const exportGroupBuyings = async (params = {}) => {
    try {
      const response = await api.get('/admin/group-buying/export/', {
        params,
        responseType: 'blob'
      })
      
      // 创建下载链接
      const blob = new Blob([response.data])
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `group_buyings_${new Date().getTime()}.xlsx`
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      window.URL.revokeObjectURL(url)
      
      ElMessage.success('合买数据导出成功')
      return response
    } catch (error) {
      console.error('导出合买数据失败:', error)
      throw error
    }
  }

  // 重置状态
  const resetState = () => {
    dashboardData.value = null
    adminUsers.value = []
    users.value = []
    groupBuyings.value = []
    logs.value = []
    notifications.value = []
    systemConfigs.value = []
    permissions.value = []
    menus.value = []
  }

  return {
    // 状态
    dashboardData,
    adminUsers,
    users,
    groupBuyings,
    logs,
    notifications,
    systemConfigs,
    permissions,
    menus,
    
    // 仪表板
    getDashboardData,
    
    // 管理员管理
    getAdminUsers,
    createAdminUser,
    updateAdminUser,
    
    // 用户管理
    getUsers,
    createUser,
    updateUser,
    deleteUser,
    
    // 合买管理
    getGroupBuyings,
    cancelGroupBuying,
    
    // 操作日志
    getLogs,
    
    // 通知管理
    getNotifications,
    markNotificationRead,
    createNotification,
    
    // 系统配置
    getSystemConfigs,
    updateSystemConfig,
    
    // 权限管理
    getPermissions,
    
    // 菜单管理
    getMenus,
    
    // 统计和批量操作
    getStats,
    batchUpdateUsers,
    batchDeleteUsers,
    
    // 导出功能
    exportUsers,
    exportGroupBuyings,
    
    // 短信管理
    getSMSConfigs,
    getSMSTemplates,
    sendSMS,
    
    // 工具方法
    resetState
  }
})
