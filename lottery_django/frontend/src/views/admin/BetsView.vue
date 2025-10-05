<template>
  <div class="bets-management">
    <el-card class="page-header">
      <template #header>
        <div class="card-header">
          <span>投注管理</span>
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
        <el-form-item label="彩票类型">
          <el-select v-model="filterForm.lottery_type" placeholder="请选择">
            <el-option label="全部" value="" />
            <el-option label="双色球" value="ssq" />
            <el-option label="大乐透" value="dlt" />
            <el-option label="福彩3D" value="fc3d" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="filterForm.status" placeholder="请选择">
            <el-option label="全部" value="" />
            <el-option label="待确认" value="pending" />
            <el-option label="已确认" value="confirmed" />
            <el-option label="已取消" value="cancelled" />
            <el-option label="已完成" value="completed" />
          </el-select>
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
          <el-button type="primary" @click="searchBets">搜索</el-button>
          <el-button @click="resetFilter">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 投注列表 -->
    <el-card class="table-card">
      <template #header>
        <div class="card-header">
          <span>投注列表</span>
          <div>
            <el-button type="success" @click="exportBets">
              <el-icon><Download /></el-icon>
              导出
            </el-button>
            <el-button type="danger" @click="batchCancel">
              <el-icon><Close /></el-icon>
              批量取消
            </el-button>
          </div>
        </div>
      </template>
      
      <el-table 
        :data="bets" 
        v-loading="loading"
        @selection-change="handleSelectionChange"
      >
        <el-table-column type="selection" width="55" />
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="user_nickname" label="用户" width="100" />
        <el-table-column prop="lottery_type" label="彩票类型" width="100" />
        <el-table-column prop="lottery_period" label="期号" width="120" />
        <el-table-column prop="bet_type" label="投注类型" width="100" />
        <el-table-column prop="bet_numbers" label="投注号码" show-overflow-tooltip />
        <el-table-column prop="amount" label="投注金额" width="100">
          <template #default="{ row }">
            ¥{{ row.amount }}
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getBetStatusType(row.status)">
              {{ getBetStatusName(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="winning_amount" label="中奖金额" width="100">
          <template #default="{ row }">
            ¥{{ row.winning_amount || 0 }}
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="160" />
        <el-table-column label="操作" width="200">
          <template #default="{ row }">
            <el-button size="small" @click="viewBet(row)">查看</el-button>
            <el-button 
              size="small" 
              type="warning" 
              @click="cancelBet(row)"
              v-if="row.status === 'pending'"
            >
              取消
            </el-button>
            <el-button 
              size="small" 
              type="success" 
              @click="confirmBet(row)"
              v-if="row.status === 'pending'"
            >
              确认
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

    <!-- 投注详情对话框 -->
    <el-dialog v-model="showBetDialog" title="投注详情" width="800px">
      <el-descriptions :column="2" border>
        <el-descriptions-item label="投注ID">{{ currentBet.id }}</el-descriptions-item>
        <el-descriptions-item label="用户">{{ currentBet.user_nickname }}</el-descriptions-item>
        <el-descriptions-item label="彩票类型">{{ currentBet.lottery_type }}</el-descriptions-item>
        <el-descriptions-item label="期号">{{ currentBet.lottery_period }}</el-descriptions-item>
        <el-descriptions-item label="投注类型">{{ currentBet.bet_type }}</el-descriptions-item>
        <el-descriptions-item label="投注金额">¥{{ currentBet.amount }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="getBetStatusType(currentBet.status)">
            {{ getBetStatusName(currentBet.status) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="中奖金额">¥{{ currentBet.winning_amount || 0 }}</el-descriptions-item>
        <el-descriptions-item label="投注号码" :span="2">{{ currentBet.bet_numbers }}</el-descriptions-item>
        <el-descriptions-item label="创建时间" :span="2">{{ currentBet.created_at }}</el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh, Download, Close } from '@element-plus/icons-vue'
import api from '@/utils/api'

// 响应式数据
const loading = ref(false)
const bets = ref([])
const selectedBets = ref([])
const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)

// 对话框状态
const showBetDialog = ref(false)
const currentBet = ref({})

// 筛选表单
const filterForm = ref({
  user: '',
  lottery_type: '',
  status: '',
  date_range: []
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
    
    const response = await api.get('/api/betting/bets/', { params })
    bets.value = response.data.data.results || []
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

const searchBets = () => {
  currentPage.value = 1
  loadData()
}

const resetFilter = () => {
  filterForm.value = {
    user: '',
    lottery_type: '',
    status: '',
    date_range: []
  }
  currentPage.value = 1
  loadData()
}

const handleSelectionChange = (selection: any[]) => {
  selectedBets.value = selection
}

const viewBet = (row: any) => {
  currentBet.value = row
  showBetDialog.value = true
}

const cancelBet = async (row: any) => {
  try {
    await ElMessageBox.confirm('确定要取消这个投注吗？', '确认取消', {
      type: 'warning'
    })
    
    await api.post(`/api/betting/bets/${row.id}/cancel/`)
    ElMessage.success('取消成功')
    loadData()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('取消失败')
    }
  }
}

const confirmBet = async (row: any) => {
  try {
    await ElMessageBox.confirm('确定要确认这个投注吗？', '确认投注', {
      type: 'warning'
    })
    
    await api.post(`/api/betting/bets/${row.id}/confirm/`)
    ElMessage.success('确认成功')
    loadData()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('确认失败')
    }
  }
}

const batchCancel = async () => {
  if (selectedBets.value.length === 0) {
    ElMessage.warning('请选择要取消的投注')
    return
  }
  
  try {
    await ElMessageBox.confirm(`确定要取消选中的 ${selectedBets.value.length} 个投注吗？`, '批量取消', {
      type: 'warning'
    })
    
    const ids = selectedBets.value.map(bet => bet.id)
    await api.post('/api/betting/bets/batch-cancel/', { ids })
    ElMessage.success('批量取消成功')
    loadData()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('批量取消失败')
    }
  }
}

const exportBets = async () => {
  try {
    const params = { ...filterForm.value }
    const response = await api.get('/api/betting/bets/export/', {
      params,
      responseType: 'blob'
    })
    
    // 创建下载链接
    const blob = new Blob([response.data])
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `bets_${new Date().getTime()}.xlsx`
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

const getBetStatusType = (status: string) => {
  const typeMap: Record<string, string> = {
    'pending': 'warning',
    'confirmed': 'success',
    'cancelled': 'danger',
    'completed': 'info'
  }
  return typeMap[status] || 'default'
}

const getBetStatusName = (status: string) => {
  const nameMap: Record<string, string> = {
    'pending': '待确认',
    'confirmed': '已确认',
    'cancelled': '已取消',
    'completed': '已完成'
  }
  return nameMap[status] || status
}

// 生命周期
onMounted(() => {
  loadData()
})
</script>

<style scoped>
.bets-management {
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
