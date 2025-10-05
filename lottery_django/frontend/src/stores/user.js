import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export const useUserStore = defineStore('user', () => {
  // State
  const currentUser = ref(null)
  const token = ref(localStorage.getItem('token'))
  const loading = ref(false)
  const error = ref(null)

  // Getters
  const isLoggedIn = computed(() => {
    return !!token.value && !!currentUser.value
  })

  const isAdmin = computed(() => {
    return currentUser.value?.is_staff || currentUser.value?.is_superuser
  })

  const userPermissions = computed(() => {
    return currentUser.value?.permissions || []
  })

  // Actions
  const setToken = (newToken) => {
    token.value = newToken
    if (newToken) {
      localStorage.setItem('token', newToken)
    } else {
      localStorage.removeItem('token')
    }
  }

  const setUser = (user) => {
    currentUser.value = user
    if (user) {
      localStorage.setItem('user', JSON.stringify(user))
    } else {
      localStorage.removeItem('user')
    }
  }

  const login = async (credentials) => {
    try {
      loading.value = true
      error.value = null
      
      // 这里应该调用登录API
      // const response = await authApi.login(credentials)
      
      // 模拟登录成功
      const mockUser = {
        id: 1,
        username: credentials.username,
        email: 'user@example.com',
        nickname: '用户昵称',
        avatar: '',
        is_staff: false,
        is_superuser: false,
        permissions: []
      }
      
      const mockToken = 'mock-jwt-token'
      
      setToken(mockToken)
      setUser(mockUser)
      
      return { user: mockUser, token: mockToken }
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  const logout = () => {
    setToken(null)
    setUser(null)
    error.value = null
  }

  const updateProfile = async (profileData) => {
    try {
      loading.value = true
      error.value = null
      
      // 这里应该调用更新用户信息API
      // const response = await userApi.updateProfile(profileData)
      
      // 模拟更新成功
      const updatedUser = { ...currentUser.value, ...profileData }
      setUser(updatedUser)
      
      return updatedUser
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  const changePassword = async (passwordData) => {
    try {
      loading.value = true
      error.value = null
      
      // 这里应该调用修改密码API
      // await userApi.changePassword(passwordData)
      
      return true
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  const hasPermission = (permission) => {
    if (!currentUser.value) return false
    
    // 超级用户拥有所有权限
    if (currentUser.value.is_superuser) return true
    
    // 检查具体权限
    return userPermissions.value.includes(permission)
  }

  const hasAnyPermission = (permissions) => {
    if (!currentUser.value) return false
    
    // 超级用户拥有所有权限
    if (currentUser.value.is_superuser) return true
    
    // 检查是否有任一权限
    return permissions.some(permission => userPermissions.value.includes(permission))
  }

  const hasAllPermissions = (permissions) => {
    if (!currentUser.value) return false
    
    // 超级用户拥有所有权限
    if (currentUser.value.is_superuser) return true
    
    // 检查是否有所有权限
    return permissions.every(permission => userPermissions.value.includes(permission))
  }

  const clearError = () => {
    error.value = null
  }

  // 用户分组管理
  const getUserGroups = async (params = {}) => {
    try {
      loading.value = true
      error.value = null
      
      // 这里应该调用获取用户分组API
      // const response = await userApi.getUserGroups(params)
      
      // 模拟数据
      const mockGroups = [
        {
          id: 1,
          name: '铜牌会员',
          level: 'bronze',
          description: '基础会员等级',
          min_points: 0,
          max_points: 999,
          upgrade_points: 1000,
          discount_rate: 0,
          bonus_rate: 0,
          withdraw_limit: 1000,
          daily_bet_limit: 5000,
          free_withdraw_count: 0,
          priority_support: false,
          exclusive_games: false,
          status: 'active',
          created_at: '2024-01-01T00:00:00Z'
        },
        {
          id: 2,
          name: '银牌会员',
          level: 'silver',
          description: '中级会员等级',
          min_points: 1000,
          max_points: 4999,
          upgrade_points: 5000,
          discount_rate: 5,
          bonus_rate: 2,
          withdraw_limit: 5000,
          daily_bet_limit: 20000,
          free_withdraw_count: 1,
          priority_support: false,
          exclusive_games: false,
          status: 'active',
          created_at: '2024-01-01T00:00:00Z'
        }
      ]
      
      return {
        results: mockGroups,
        count: mockGroups.length
      }
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  const createUserGroup = async (groupData) => {
    try {
      loading.value = true
      error.value = null
      
      // 这里应该调用创建用户分组API
      // const response = await userApi.createUserGroup(groupData)
      
      return true
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  const updateUserGroup = async (groupId, groupData) => {
    try {
      loading.value = true
      error.value = null
      
      // 这里应该调用更新用户分组API
      // const response = await userApi.updateUserGroup(groupId, groupData)
      
      return true
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  const deleteUserGroup = async (groupId) => {
    try {
      loading.value = true
      error.value = null
      
      // 这里应该调用删除用户分组API
      // await userApi.deleteUserGroup(groupId)
      
      return true
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  const getGroupMembers = async (groupId) => {
    try {
      loading.value = true
      error.value = null
      
      // 这里应该调用获取分组成员API
      // const response = await userApi.getGroupMembers(groupId)
      
      // 模拟数据
      const mockMembers = [
        {
          id: 1,
          username: 'user1',
          nickname: '用户1',
          points: 500,
          status: 'active',
          joined_at: '2024-01-01T00:00:00Z'
        },
        {
          id: 2,
          username: 'user2',
          nickname: '用户2',
          points: 1500,
          status: 'active',
          joined_at: '2024-01-02T00:00:00Z'
        }
      ]
      
      return {
        results: mockMembers,
        count: mockMembers.length
      }
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  const init = () => {
    // 从localStorage恢复用户信息
    const savedUser = localStorage.getItem('user')
    const savedUserInfo = localStorage.getItem('userInfo')
    
    if (savedUser) {
      try {
        currentUser.value = JSON.parse(savedUser)
      } catch (error) {
        console.error('解析用户信息失败:', error)
        localStorage.removeItem('user')
      }
    } else if (savedUserInfo) {
      try {
        currentUser.value = JSON.parse(savedUserInfo)
      } catch (error) {
        console.error('解析用户信息失败:', error)
        localStorage.removeItem('userInfo')
      }
    }
  }

  return {
    // State
    currentUser,
    token,
    loading,
    error,
    
    // Getters
    isLoggedIn,
    isAdmin,
    userPermissions,
    
    // Actions
    setToken,
    setUser,
    login,
    logout,
    updateProfile,
    changePassword,
    hasPermission,
    hasAnyPermission,
    hasAllPermissions,
    clearError,
    
    // User Group Management
    getUserGroups,
    createUserGroup,
    updateUserGroup,
    deleteUserGroup,
    getGroupMembers,
    
    init
  }
})
