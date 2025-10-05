<template>
  <div class="payments-management">
    <el-card class="page-header">
      <template #header>
        <div class="card-header">
          <span>支付管理</span>
          <el-button type="primary" @click="refreshData">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
      </template>
    </el-card>

    <!-- 搜索筛选 -->
    <el-card class="filter-card">
      <el-form :model="filterForm" inline>
        <el-form-item label="用户">
          <el-input v-model="filterForm.user" placeholder="用户名或昵称" />
        </el-form-item>
        <el-form-item label="支付方式">
          <el-select v-model="filterForm.payment_method" placeholder="请选择">
            <el-option label="全部" value="" />
            <el-option label="支付宝" value="alipay" />
            <el-option label="微信支付" value="wechat" />
            <el-option label="银行卡" value="bank" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="filterForm.status" placeholder="请选择">
            <el-option label="全部" value="" />
            <el-option label="待支付" value="pending" />
            <el-option label="处理中" value="processing" />
            <el-option label="已完成" value="completed" />
            <el-option label="失败" value="failed" />
            <el-option label="已取消" value="cancelled" />
          </el-select>
        </el-form-item>
        <el-form-item label="金额范围">
          <el-input-number v-model="filterForm.min_amount" placeholder="最小金额" />
          <span style="margin: 0 10px;">-</span>
          <el-input-number v-model="filterForm.max_amount" placeholder="最大金额" />
        </el-form-item>
        <el-form-item label="时间范围">
          <el-date-picker
            v-model="filterForm.date_range"
            type="datetimerange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="searchPayments">搜索</el-button>
          <el-button @click="resetFilter">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 支付列表 -->
    <el-card class="table-card">
      <template #header>
        <div class="card-header">
          <span>支付列表</span>
          <div>
            <el-button type="success" @click="exportPayments">
              <el-icon><Download /></el-icon>
              导出
            </el-button>
            <el-button type="warning" @click="batchRefund">
              <el-icon><RefreshLeft /></el-icon>
              批量退款
            </el-button>
          </div>
        </div>
      </template>
      
      <el-table 
        :data="payments" 
        v-loading="loading"
        @selection-change="handleSelectionChange"
      >
        <el-table-column type="selection" width="55" />
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="user_nickname" label="用户" width="100" />
        <el-table-column prop="order_number" label="订单号" width="150" />
        <el-table-column prop="amount" label="金额" width="100">
          <template #default="{ row }">
            ¥{{ row.amount }}
          </template>
        </el-table-column>
        <el-table-column prop="payment_method" label="支付方式" width="100" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getPaymentStatusType(row.status)">
              {{ getPaymentStatusName(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="transaction_id" label="交易ID" width="150" show-overflow-tooltip />
        <el-table-column prop="fee" label="手续费" width="80">
          <template #default="{ row }">
            ¥{{ row.fee || 0 }}
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="160" />
        <el-table-column prop="completed_at" label="完成时间" width="160" />
        <el-table-column label="操作" width="200">
          <template #default="{ row }">
            <el-button size="small" @click="viewPayment(row)">查看</el-button>
            <el-button 
              size="small" 
              type="success" 
              @click="confirmPayment(row)"
              v-if="row.status === 'processing'"
            >
              确认
            </el-button>
            <el-button 
              size="small" 
              type="warning" 
              @click="refundPayment(row)"
              v-if="row.status === 'completed'"
            >
              退款
            </el-button>
            <el-button 
              size="small" 
              type="danger" 
              @click="cancelPayment(row)"
              v-if="row.status === 'pending'"
            >
              取消
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-container">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="total"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>

    <!-- 支付详情对话框 -->
    <el-dialog v-model="showPaymentDialog" title="支付详情" width="800px">
      <el-descriptions :column="2" border>
        <el-descriptions-item label="支付ID">{{ currentPayment.id }}</el-descriptions-item>
        <el-descriptions-item label="用户">{{ currentPayment.user_nickname }}</el-descriptions-item>
        <el-descriptions-item label="订单号">{{ currentPayment.order_number }}</el-descriptions-item>
        <el-descriptions-item label="金额">¥{{ currentPayment.amount }}</el-descriptions-item>
        <el-descriptions-item label="支付方式">{{ currentPayment.payment_method }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="getPaymentStatusType(currentPayment.status)">
            {{ getPaymentStatusName(currentPayment.status) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="交易ID">{{ currentPayment.transaction_id }}</el-descriptions-item>
        <el-descriptions-item label="手续费">¥{{ currentPayment.fee || 0 }}</el-descriptions-item>
        <el-descriptions-item label="创建时间" :span="2">{{ currentPayment.created_at }}</el-descriptions-item>
        <el-descriptions-item label="完成时间" :span="2">{{ currentPayment.completed_at || '未完成' }}</el-descriptions-item>
      </el-descriptions>
    </el-dialog>

    <!-- 退款对话框 -->
    <el-dialog v-model="showRefundDialog" title="退款" width="500px">
      <el-form :model="refundForm" label-width="100px">
        <el-form-item label="退款金额">
          <el-input-number v-model="refundForm.amount" :precision="2" />
        </el-form-item>
        <el-form-item label="退款原因">
          <el-input 
            v-model="refundForm.reason" 
            type="textarea" 
            placeholder="请输入退款原因"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showRefundDialog = false">取消</el-button>
        <el-button type="primary" @click="confirmRefund">确认退款</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh, Download, RefreshLeft } from '@element-plus/icons-vue'
import api from '@/utils/api'

// 响应式数据
const loading = ref(false)
const payments = ref([])
const selectedPayments = ref([])
const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)

// 对话框状态
const showPaymentDialog = ref(false)
const showRefundDialog = ref(false)
const currentPayment = ref({})

// 筛选表单
const filterForm = ref({
  user: '',
  payment_method: '',
  status: '',
  min_amount: null,
  max_amount: null,
  date_range: []
})

// 退款表单
const refundForm = ref({
  amount: 0,
  reason: ''
})

// 方法
const loadData = async () => {
  loading.value = true
  try {
    const params = {
      page: currentPage.value,
      page_size: pageSize.value,
      ...filterForm.value
    }
    
    const response = await api.get('/api/payments/', { params })
    payments.value = response.data.data.results || []
    total.value = response.data.data.count || 0
  } catch (error) {
    ElMessage.error('加载数据失败')
    console.error('加载数据失败:', error)
  } finally {
    loading.value = false
  }
}

const refreshData = () => {
  loadData()
}

const searchPayments = () => {
  currentPage.value = 1
  loadData()
}

const resetFilter = () => {
  filterForm.value = {
    user: '',
    payment_method: '',
    status: '',
    min_amount: null,
    max_amount: null,
    date_range: []
  }
  currentPage.value = 1
  loadData()
}

const handleSelectionChange = (selection: any[]) => {
  selectedPayments.value = selection
}

const viewPayment = (row: any) => {
  currentPayment.value = row
  showPaymentDialog.value = true
}

const confirmPayment = async (row: any) => {
  try {
    await ElMessageBox.confirm('确定要确认这个支付吗？', '确认支付', {
      type: 'warning'
    })
    
    await api.post(`/api/payments/${row.id}/confirm/`)
    ElMessage.success('确认成功')
    loadData()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('确认失败')
    }
  }
}

const refundPayment = (row: any) => {
  currentPayment.value = row
  refundForm.value = {
    amount: row.amount,
    reason: ''
  }
  showRefundDialog.value = true
}

const confirmRefund = async () => {
  try {
    await api.post(`/api/payments/${currentPayment.value.id}/refund/`, refundForm.value)
    ElMessage.success('退款成功')
    showRefundDialog.value = false
    loadData()
  } catch (error) {
    ElMessage.error('退款失败')
  }
}

const cancelPayment = async (row: any) => {
  try {
    await ElMessageBox.confirm('确定要取消这个支付吗？', '确认取消', {
      type: 'warning'
    })
    
    await api.post(`/api/payments/${row.id}/cancel/`)
    ElMessage.success('取消成功')
    loadData()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('取消失败')
    }
  }
}

const batchRefund = async () => {
  if (selectedPayments.value.length === 0) {
    ElMessage.warning('请选择要退款的支付')
    return
  }
  
  try {
    await ElMessageBox.confirm(`确定要退款选中的 ${selectedPayments.value.length} 个支付吗？`, '批量退款', {
      type: 'warning'
    })
    
    const ids = selectedPayments.value.map(payment => payment.id)
    await api.post('/api/payments/batch-refund/', { ids })
    ElMessage.success('批量退款成功')
    loadData()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('批量退款失败')
    }
  }
}

const exportPayments = async () => {
  try {
    const params = { ...filterForm.value }
    const response = await api.get('/api/payments/export/', {
      params,
      responseType: 'blob'
    })
    
    // 创建下载链接
    const blob = new Blob([response.data])
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `payments_${new Date().getTime()}.xlsx`
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(url)
    
    ElMessage.success('导出成功')
  } catch (error) {
    ElMessage.error('导出失败')
  }
}

const handleSizeChange = (size: number) => {
  pageSize.value = size
  currentPage.value = 1
  loadData()
}

const handleCurrentChange = (page: number) => {
  currentPage.value = page
  loadData()
}

const getPaymentStatusType = (status: string) => {
  const typeMap: Record<string, string> = {
    'pending': 'warning',
    'processing': 'info',
    'completed': 'success',
    'failed': 'danger',
    'cancelled': 'info'
  }
  return typeMap[status] || 'default'
}

const getPaymentStatusName = (status: string) => {
  const nameMap: Record<string, string> = {
    'pending': '待支付',
    'processing': '处理中',
    'completed': '已完成',
    'failed': '失败',
    'cancelled': '已取消'
  }
  return nameMap[status] || status
}

// 生命周期
onMounted(() => {
  loadData()
})
</script>

<style scoped>
.payments-management {
  padding: 0;
}

.page-header {
  margin-bottom: 20px;
}

.filter-card {
  margin-bottom: 20px;
}

.table-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.card-header span {
  font-size: 16px;
  font-weight: 500;
}

.pagination-container {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}
</style>
