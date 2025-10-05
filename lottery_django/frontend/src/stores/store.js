import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '@/utils/api'

export const useStoreStore = defineStore('store', () => {
  // 状态
  const stores = ref([])
  const currentStore = ref(null)
  const loading = ref(false)
  const stats = ref({
    total_stores: 0,
    active_stores: 0,
    total_sales: 0,
    total_commission: 0,
    total_staff: 0
  })

  // 计算属性
  const activeStores = computed(() => 
    stores.value.filter(store => store.status === 'active')
  )

  const totalSales = computed(() => 
    stores.value.reduce((sum, store) => sum + Number(store.total_sales), 0)
  )

  const totalCommission = computed(() => 
    stores.value.reduce((sum, store) => sum + Number(store.total_commission), 0)
  )

  // 店铺管理
  const getStores = async (params = {}) => {
    try {
      loading.value = true
      const response = await api.get('/stores/stores/', { params })
      stores.value = response.data.results || response.data
      return response.data
    } catch (error) {
      console.error('获取店铺列表失败:', error)
      throw error
    } finally {
      loading.value = false
    }
  }

  const getStore = async (id) => {
    try {
      const response = await api.get(`/stores/stores/${id}/`)
      currentStore.value = response.data
      return response.data
    } catch (error) {
      console.error('获取店铺详情失败:', error)
      throw error
    }
  }

  const createStore = async (data) => {
    try {
      const response = await api.post('/stores/stores/', data)
      stores.value.unshift(response.data)
      return response.data
    } catch (error) {
      console.error('创建店铺失败:', error)
      throw error
    }
  }

  const updateStore = async (id, data) => {
    try {
      const response = await api.put(`/stores/stores/${id}/`, data)
      const index = stores.value.findIndex(store => store.id === id)
      if (index !== -1) {
        stores.value[index] = response.data
      }
      if (currentStore.value && currentStore.value.id === id) {
        currentStore.value = response.data
      }
      return response.data
    } catch (error) {
      console.error('更新店铺失败:', error)
      throw error
    }
  }

  const deleteStore = async (id) => {
    try {
      await api.delete(`/stores/stores/${id}/`)
      stores.value = stores.value.filter(store => store.id !== id)
      if (currentStore.value && currentStore.value.id === id) {
        currentStore.value = null
      }
    } catch (error) {
      console.error('删除店铺失败:', error)
      throw error
    }
  }

  // 店铺统计
  const getStoreStatistics = async (id) => {
    try {
      const response = await api.get(`/stores/stores/${id}/statistics/`)
      return response.data
    } catch (error) {
      console.error('获取店铺统计失败:', error)
      throw error
    }
  }

  const getDashboardStats = async () => {
    try {
      const response = await api.get('/stores/dashboard/')
      stats.value = response.data
      return response.data
    } catch (error) {
      console.error('获取仪表板统计失败:', error)
      throw error
    }
  }

  // 员工管理
  const getStoreStaff = async (storeId) => {
    try {
      const response = await api.get(`/stores/stores/${storeId}/staff/`)
      return response.data
    } catch (error) {
      console.error('获取店铺员工失败:', error)
      throw error
    }
  }

  const addStoreStaff = async (storeId, data) => {
    try {
      const response = await api.post(`/stores/stores/${storeId}/add_staff/`, data)
      return response.data
    } catch (error) {
      console.error('添加员工失败:', error)
      throw error
    }
  }

  const updateStaffPermissions = async (staffId, permissions) => {
    try {
      const response = await api.post(`/stores/staff/${staffId}/update_permissions/`, permissions)
      return response.data
    } catch (error) {
      console.error('更新员工权限失败:', error)
      throw error
    }
  }

  const deactivateStaff = async (staffId) => {
    try {
      const response = await api.post(`/stores/staff/${staffId}/deactivate/`)
      return response.data
    } catch (error) {
      console.error('停用员工失败:', error)
      throw error
    }
  }

  // 积分管理
  const getStorePoints = async (params = {}) => {
    try {
      const response = await api.get('/stores/points/', { params })
      return response.data
    } catch (error) {
      console.error('获取积分记录失败:', error)
      throw error
    }
  }

  const earnPoints = async (data) => {
    try {
      const response = await api.post('/stores/points/earn_points/', data)
      return response.data
    } catch (error) {
      console.error('获得积分失败:', error)
      throw error
    }
  }

  const spendPoints = async (data) => {
    try {
      const response = await api.post('/stores/points/spend_points/', data)
      return response.data
    } catch (error) {
      console.error('消费积分失败:', error)
      throw error
    }
  }

  // 红包管理
  const getStoreRedPackets = async (storeId, params = {}) => {
    try {
      const response = await api.get(`/stores/stores/${storeId}/red_packets/`, { params })
      return response.data
    } catch (error) {
      console.error('获取红包列表失败:', error)
      throw error
    }
  }

  const createRedPacket = async (storeId, data) => {
    try {
      const response = await api.post(`/stores/stores/${storeId}/create_red_packet/`, data)
      return response.data
    } catch (error) {
      console.error('创建红包失败:', error)
      throw error
    }
  }

  const useRedPacket = async (packetId, data) => {
    try {
      const response = await api.post(`/stores/red-packets/${packetId}/use_packet/`, data)
      return response.data
    } catch (error) {
      console.error('使用红包失败:', error)
      throw error
    }
  }

  // 交易管理
  const getStoreTransactions = async (storeId, params = {}) => {
    try {
      const response = await api.get(`/stores/stores/${storeId}/transactions/`, { params })
      return response.data
    } catch (error) {
      console.error('获取交易记录失败:', error)
      throw error
    }
  }

  const createTransaction = async (data) => {
    try {
      const response = await api.post('/stores/transactions/', data)
      return response.data
    } catch (error) {
      console.error('创建交易记录失败:', error)
      throw error
    }
  }

  // 收款管理
  const getStoreCollections = async (params = {}) => {
    try {
      const response = await api.get('/stores/collections/', { params })
      return response.data
    } catch (error) {
      console.error('获取收款记录失败:', error)
      throw error
    }
  }

  const createCollection = async (data) => {
    try {
      const response = await api.post('/stores/collections/', data)
      return response.data
    } catch (error) {
      console.error('创建收款记录失败:', error)
      throw error
    }
  }

  const completeCollection = async (collectionId, data) => {
    try {
      const response = await api.post(`/stores/collections/${collectionId}/complete_collection/`, data)
      return response.data
    } catch (error) {
      console.error('完成收款失败:', error)
      throw error
    }
  }

  // 重置状态
  const resetStore = () => {
    currentStore.value = null
  }

  const resetStores = () => {
    stores.value = []
  }

  return {
    // 状态
    stores,
    currentStore,
    loading,
    stats,
    
    // 计算属性
    activeStores,
    totalSales,
    totalCommission,
    
    // 店铺管理
    getStores,
    getStore,
    createStore,
    updateStore,
    deleteStore,
    
    // 统计
    getStoreStatistics,
    getDashboardStats,
    
    // 员工管理
    getStoreStaff,
    addStoreStaff,
    updateStaffPermissions,
    deactivateStaff,
    
    // 积分管理
    getStorePoints,
    earnPoints,
    spendPoints,
    
    // 红包管理
    getStoreRedPackets,
    createRedPacket,
    useRedPacket,
    
    // 交易管理
    getStoreTransactions,
    createTransaction,
    
    // 收款管理
    getStoreCollections,
    createCollection,
    completeCollection,
    
    // 重置
    resetStore,
    resetStores
  }
})
