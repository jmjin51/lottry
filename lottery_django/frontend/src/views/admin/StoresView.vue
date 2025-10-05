<template>
  <div class="stores-view">
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-left">
        <h1>店铺管理</h1>
        <p>管理所有店铺信息、员工、积分和红包</p>
      </div>
      <div class="header-right">
        <el-button type="primary" @click="showCreateDialog = true">
          <el-icon><Plus /></el-icon>
          新增店铺
        </el-button>
      </div>
    </div>

    <!-- 统计卡片 -->
    <div class="stats-cards">
      <el-card class="stat-card">
        <div class="stat-content">
          <div class="stat-icon">
            <el-icon><Shop /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.total_stores }}</div>
            <div class="stat-label">总店铺数</div>
          </div>
        </div>
      </el-card>
      
      <el-card class="stat-card">
        <div class="stat-content">
          <div class="stat-icon active">
            <el-icon><Check /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.active_stores }}</div>
            <div class="stat-label">营业中</div>
          </div>
        </div>
      </el-card>
      
      <el-card class="stat-card">
        <div class="stat-content">
          <div class="stat-icon sales">
            <el-icon><Money /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">¥{{ formatMoney(stats.total_sales) }}</div>
            <div class="stat-label">总销售额</div>
          </div>
        </div>
      </el-card>
      
      <el-card class="stat-card">
        <div class="stat-content">
          <div class="stat-icon commission">
            <el-icon><TrendCharts /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">¥{{ formatMoney(stats.total_commission) }}</div>
            <div class="stat-label">总佣金</div>
          </div>
        </div>
      </el-card>
    </div>

    <!-- 搜索和筛选 -->
    <el-card class="search-card">
      <div class="search-form">
        <el-form :model="searchForm" inline>
          <el-form-item label="店铺名称">
            <el-input
              v-model="searchForm.store_name"
              placeholder="请输入店铺名称"
              clearable
              style="width: 200px"
            />
          </el-form-item>
          <el-form-item label="店铺编码">
            <el-input
              v-model="searchForm.store_code"
              placeholder="请输入店铺编码"
              clearable
              style="width: 200px"
            />
          </el-form-item>
          <el-form-item label="状态">
            <el-select
              v-model="searchForm.status"
              placeholder="请选择状态"
              clearable
              style="width: 150px"
            >
              <el-option label="营业中" value="active" />
              <el-option label="暂停营业" value="inactive" />
              <el-option label="已关闭" value="closed" />
              <el-option label="待审核" value="pending" />
            </el-select>
          </el-form-item>
          <el-form-item label="等级">
            <el-select
              v-model="searchForm.level"
              placeholder="请选择等级"
              clearable
              style="width: 150px"
            >
              <el-option label="铜牌" value="bronze" />
              <el-option label="银牌" value="silver" />
              <el-option label="金牌" value="gold" />
              <el-option label="白金" value="platinum" />
              <el-option label="钻石" value="diamond" />
            </el-select>
          </el-form-item>
          <el-form-item>
            <el-button type="primary" @click="handleSearch">
              <el-icon><Search /></el-icon>
              搜索
            </el-button>
            <el-button @click="handleReset">
              <el-icon><Refresh /></el-icon>
              重置
            </el-button>
          </el-form-item>
        </el-form>
      </div>
    </el-card>

    <!-- 店铺列表 -->
    <el-card class="table-card">
      <el-table
        :data="stores"
        v-loading="loading"
        stripe
        style="width: 100%"
      >
        <el-table-column prop="store_code" label="店铺编码" width="120" />
        <el-table-column prop="store_name" label="店铺名称" width="200" />
        <el-table-column prop="contact_person" label="联系人" width="120" />
        <el-table-column prop="phone" label="联系电话" width="130" />
        <el-table-column prop="address" label="地址" min-width="200" show-overflow-tooltip />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="level" label="等级" width="100">
          <template #default="{ row }">
            <el-tag :type="getLevelType(row.level)">
              {{ getLevelText(row.level) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="total_sales" label="总销售额" width="120">
          <template #default="{ row }">
            ¥{{ formatMoney(row.total_sales) }}
          </template>
        </el-table-column>
        <el-table-column prop="total_commission" label="总佣金" width="120">
          <template #default="{ row }">
            ¥{{ formatMoney(row.total_commission) }}
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="160">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="viewStore(row)">
              <el-icon><View /></el-icon>
              查看
            </el-button>
            <el-button size="small" type="primary" @click="editStore(row)">
              <el-icon><Edit /></el-icon>
              编辑
            </el-button>
            <el-button size="small" type="danger" @click="deleteStore(row)">
              <el-icon><Delete /></el-icon>
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.size"
          :page-sizes="[10, 20, 50, 100]"
          :total="pagination.total"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handlePageChange"
        />
      </div>
    </el-card>

    <!-- 创建/编辑店铺对话框 -->
    <el-dialog
      v-model="showCreateDialog"
      :title="editingStore ? '编辑店铺' : '新增店铺'"
      width="800px"
      @close="resetForm"
    >
      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        label-width="100px"
      >
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="店铺编码" prop="store_code">
              <el-input v-model="form.store_code" placeholder="请输入店铺编码" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="店铺名称" prop="store_name">
              <el-input v-model="form.store_name" placeholder="请输入店铺名称" />
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="联系人" prop="contact_person">
              <el-input v-model="form.contact_person" placeholder="请输入联系人" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="联系电话" prop="phone">
              <el-input v-model="form.phone" placeholder="请输入联系电话" />
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-form-item label="邮箱">
          <el-input v-model="form.email" placeholder="请输入邮箱" />
        </el-form-item>
        
        <el-form-item label="店铺地址" prop="address">
          <el-input v-model="form.address" placeholder="请输入店铺地址" />
        </el-form-item>
        
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="省份" prop="province">
              <el-input v-model="form.province" placeholder="请输入省份" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="城市" prop="city">
              <el-input v-model="form.city" placeholder="请输入城市" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="区县" prop="district">
              <el-input v-model="form.district" placeholder="请输入区县" />
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="营业时间">
              <el-input v-model="form.business_hours" placeholder="如：09:00-21:00" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="佣金比例(%)">
              <el-input-number
                v-model="form.commission_rate"
                :min="0"
                :max="100"
                :precision="2"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-form-item label="店铺描述">
          <el-input
            v-model="form.description"
            type="textarea"
            :rows="3"
            placeholder="请输入店铺描述"
          />
        </el-form-item>
      </el-form>
      
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="showCreateDialog = false">取消</el-button>
          <el-button type="primary" @click="handleSubmit" :loading="submitting">
            {{ editingStore ? '更新' : '创建' }}
          </el-button>
        </div>
      </template>
    </el-dialog>

    <!-- 店铺详情对话框 -->
    <el-dialog
      v-model="showDetailDialog"
      title="店铺详情"
      width="1000px"
    >
      <div v-if="currentStore" class="store-detail">
        <!-- 基本信息 -->
        <el-card class="detail-card">
          <template #header>
            <div class="card-header">
              <span>基本信息</span>
            </div>
          </template>
          <el-descriptions :column="2" border>
            <el-descriptions-item label="店铺编码">{{ currentStore.store_code }}</el-descriptions-item>
            <el-descriptions-item label="店铺名称">{{ currentStore.store_name }}</el-descriptions-item>
            <el-descriptions-item label="联系人">{{ currentStore.contact_person }}</el-descriptions-item>
            <el-descriptions-item label="联系电话">{{ currentStore.phone }}</el-descriptions-item>
            <el-descriptions-item label="邮箱">{{ currentStore.email || '-' }}</el-descriptions-item>
            <el-descriptions-item label="营业时间">{{ currentStore.business_hours }}</el-descriptions-item>
            <el-descriptions-item label="状态">
              <el-tag :type="getStatusType(currentStore.status)">
                {{ getStatusText(currentStore.status) }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="等级">
              <el-tag :type="getLevelType(currentStore.level)">
                {{ getLevelText(currentStore.level) }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="地址" :span="2">{{ currentStore.address }}</el-descriptions-item>
            <el-descriptions-item label="描述" :span="2">{{ currentStore.description || '-' }}</el-descriptions-item>
          </el-descriptions>
        </el-card>

        <!-- 财务信息 -->
        <el-card class="detail-card">
          <template #header>
            <div class="card-header">
              <span>财务信息</span>
            </div>
          </template>
          <el-descriptions :column="2" border>
            <el-descriptions-item label="佣金比例">{{ currentStore.commission_rate }}%</el-descriptions-item>
            <el-descriptions-item label="最小提现金额">¥{{ formatMoney(currentStore.min_withdraw_amount) }}</el-descriptions-item>
            <el-descriptions-item label="最大提现金额">¥{{ formatMoney(currentStore.max_withdraw_amount) }}</el-descriptions-item>
            <el-descriptions-item label="总销售额">¥{{ formatMoney(currentStore.total_sales) }}</el-descriptions-item>
            <el-descriptions-item label="总佣金">¥{{ formatMoney(currentStore.total_commission) }}</el-descriptions-item>
            <el-descriptions-item label="客户数量">{{ currentStore.customer_count }}</el-descriptions-item>
            <el-descriptions-item label="订单数量">{{ currentStore.order_count }}</el-descriptions-item>
            <el-descriptions-item label="创建时间">{{ formatDate(currentStore.created_at) }}</el-descriptions-item>
          </el-descriptions>
        </el-card>

        <!-- 操作按钮 -->
        <div class="detail-actions">
          <el-button type="primary" @click="editStore(currentStore)">
            <el-icon><Edit /></el-icon>
            编辑店铺
          </el-button>
          <el-button @click="viewStaff(currentStore)">
            <el-icon><User /></el-icon>
            查看员工
          </el-button>
          <el-button @click="viewTransactions(currentStore)">
            <el-icon><Money /></el-icon>
            查看流水
          </el-button>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { 
  Plus, Search, Refresh, View, Edit, Delete, 
  Shop, Check, Money, TrendCharts, User 
} from '@element-plus/icons-vue'
import { useStoreStore } from '@/stores/store'

const storeStore = useStoreStore()

// 响应式数据
const loading = ref(false)
const submitting = ref(false)
const showCreateDialog = ref(false)
const showDetailDialog = ref(false)
const editingStore = ref(null)
const currentStore = ref(null)

// 统计数据
const stats = ref({
  total_stores: 0,
  active_stores: 0,
  total_sales: 0,
  total_commission: 0
})

// 搜索表单
const searchForm = reactive({
  store_name: '',
  store_code: '',
  status: '',
  level: ''
})

// 分页
const pagination = reactive({
  page: 1,
  size: 20,
  total: 0
})

// 店铺列表
const stores = ref([])

// 表单数据
const form = reactive({
  store_code: '',
  store_name: '',
  contact_person: '',
  phone: '',
  email: '',
  address: '',
  province: '',
  city: '',
  district: '',
  business_hours: '09:00-21:00',
  commission_rate: 5.00,
  description: ''
})

// 表单验证规则
const rules = {
  store_code: [
    { required: true, message: '请输入店铺编码', trigger: 'blur' }
  ],
  store_name: [
    { required: true, message: '请输入店铺名称', trigger: 'blur' }
  ],
  contact_person: [
    { required: true, message: '请输入联系人', trigger: 'blur' }
  ],
  phone: [
    { required: true, message: '请输入联系电话', trigger: 'blur' }
  ],
  address: [
    { required: true, message: '请输入店铺地址', trigger: 'blur' }
  ],
  province: [
    { required: true, message: '请输入省份', trigger: 'blur' }
  ],
  city: [
    { required: true, message: '请输入城市', trigger: 'blur' }
  ],
  district: [
    { required: true, message: '请输入区县', trigger: 'blur' }
  ]
}

// 计算属性
const formRef = ref()

// 方法
const loadStores = async () => {
  try {
    loading.value = true
    const params = {
      page: pagination.page,
      size: pagination.size,
      ...searchForm
    }
    
    const response = await storeStore.getStores(params)
    stores.value = response.results
    pagination.total = response.count
  } catch (error) {
    ElMessage.error('加载店铺列表失败')
  } finally {
    loading.value = false
  }
}

const loadStats = async () => {
  try {
    const response = await storeStore.getDashboardStats()
    stats.value = response
  } catch (error) {
    ElMessage.error('加载统计数据失败')
  }
}

const handleSearch = () => {
  pagination.page = 1
  loadStores()
}

const handleReset = () => {
  Object.keys(searchForm).forEach(key => {
    searchForm[key] = ''
  })
  pagination.page = 1
  loadStores()
}

const handlePageChange = (page) => {
  pagination.page = page
  loadStores()
}

const handleSizeChange = (size) => {
  pagination.size = size
  pagination.page = 1
  loadStores()
}

const viewStore = (store) => {
  currentStore.value = store
  showDetailDialog.value = true
}

const editStore = (store) => {
  editingStore.value = store
  Object.keys(form).forEach(key => {
    form[key] = store[key] || ''
  })
  showCreateDialog.value = true
}

const deleteStore = async (store) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除店铺"${store.store_name}"吗？`,
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    await storeStore.deleteStore(store.id)
    ElMessage.success('删除成功')
    loadStores()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

const handleSubmit = async () => {
  try {
    await formRef.value.validate()
    submitting.value = true
    
    if (editingStore.value) {
      await storeStore.updateStore(editingStore.value.id, form)
      ElMessage.success('更新成功')
    } else {
      await storeStore.createStore(form)
      ElMessage.success('创建成功')
    }
    
    showCreateDialog.value = false
    loadStores()
  } catch (error) {
    ElMessage.error(editingStore.value ? '更新失败' : '创建失败')
  } finally {
    submitting.value = false
  }
}

const resetForm = () => {
  editingStore.value = null
  Object.keys(form).forEach(key => {
    form[key] = key === 'business_hours' ? '09:00-21:00' : 
                key === 'commission_rate' ? 5.00 : ''
  })
  formRef.value?.resetFields()
}

const viewStaff = (store) => {
  // 跳转到员工管理页面
  ElMessage.info('跳转到员工管理页面')
}

const viewTransactions = (store) => {
  // 跳转到流水管理页面
  ElMessage.info('跳转到流水管理页面')
}

// 工具方法
const getStatusType = (status) => {
  const types = {
    'active': 'success',
    'inactive': 'warning',
    'closed': 'danger',
    'pending': 'info'
  }
  return types[status] || 'info'
}

const getStatusText = (status) => {
  const texts = {
    'active': '营业中',
    'inactive': '暂停营业',
    'closed': '已关闭',
    'pending': '待审核'
  }
  return texts[status] || status
}

const getLevelType = (level) => {
  const types = {
    'bronze': '',
    'silver': 'info',
    'gold': 'warning',
    'platinum': 'success',
    'diamond': 'danger'
  }
  return types[level] || ''
}

const getLevelText = (level) => {
  const texts = {
    'bronze': '铜牌',
    'silver': '银牌',
    'gold': '金牌',
    'platinum': '白金',
    'diamond': '钻石'
  }
  return texts[level] || level
}

const formatMoney = (amount) => {
  return Number(amount).toLocaleString()
}

const formatDate = (date) => {
  return new Date(date).toLocaleString()
}

// 生命周期
onMounted(() => {
  loadStores()
  loadStats()
})
</script>

<style scoped>
.stores-view {
  padding: 20px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.header-left h1 {
  margin: 0 0 8px 0;
  font-size: 24px;
  font-weight: 600;
}

.header-left p {
  margin: 0;
  color: #666;
  font-size: 14px;
}

.stats-cards {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 20px;
  margin-bottom: 20px;
}

.stat-card {
  border: none;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.stat-content {
  display: flex;
  align-items: center;
  padding: 10px 0;
}

.stat-icon {
  width: 50px;
  height: 50px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-right: 15px;
  font-size: 24px;
  color: white;
  background: #409eff;
}

.stat-icon.active {
  background: #67c23a;
}

.stat-icon.sales {
  background: #e6a23c;
}

.stat-icon.commission {
  background: #f56c6c;
}

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 24px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 4px;
}

.stat-label {
  font-size: 14px;
  color: #909399;
}

.search-card {
  margin-bottom: 20px;
}

.search-form {
  padding: 10px 0;
}

.table-card {
  margin-bottom: 20px;
}

.pagination {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}

.dialog-footer {
  text-align: right;
}

.store-detail {
  max-height: 600px;
  overflow-y: auto;
}

.detail-card {
  margin-bottom: 20px;
}

.card-header {
  font-weight: 600;
  font-size: 16px;
}

.detail-actions {
  display: flex;
  gap: 10px;
  justify-content: center;
  margin-top: 20px;
}
</style>
