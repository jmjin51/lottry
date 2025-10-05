<template>
  <div class="group-buying-view">
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-left">
        <h2>合买管理</h2>
        <p>管理所有合买活动</p>
      </div>
      <div class="header-right">
        <el-button type="primary" @click="refreshData">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
        <el-button type="success" @click="exportData">
          <el-icon><Download /></el-icon>
          导出
        </el-button>
      </div>
    </div>

    <!-- 搜索和筛选 -->
    <div class="search-section">
      <el-card>
        <el-form :model="searchForm" inline>
          <el-form-item label="合买ID">
            <el-input v-model="searchForm.group_buying_id" placeholder="输入合买ID" clearable />
          </el-form-item>
          <el-form-item label="创建者">
            <el-input v-model="searchForm.creator" placeholder="输入创建者用户名" clearable />
          </el-form-item>
          <el-form-item label="状态">
            <el-select v-model="searchForm.status" placeholder="选择状态" clearable>
              <el-option label="进行中" value="active" />
              <el-option label="已完成" value="completed" />
              <el-option label="已取消" value="cancelled" />
              <el-option label="已过期" value="expired" />
            </el-select>
          </el-form-item>
          <el-form-item label="创建时间">
            <el-date-picker
              v-model="searchForm.date_range"
              type="datetimerange"
              range-separator="至"
              start-placeholder="开始时间"
              end-placeholder="结束时间"
              format="YYYY-MM-DD HH:mm:ss"
              value-format="YYYY-MM-DD HH:mm:ss"
            />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" @click="handleSearch">
              <el-icon><Search /></el-icon>
              搜索
            </el-button>
            <el-button @click="resetSearch">
              <el-icon><Refresh /></el-icon>
              重置
            </el-button>
          </el-form-item>
        </el-form>
      </el-card>
    </div>

    <!-- 数据表格 -->
    <div class="table-section">
      <el-card>
        <template #header>
          <div class="card-header">
            <span>合买列表</span>
            <div class="header-actions">
              <el-button-group>
                <el-button :type="viewMode === 'table' ? 'primary' : ''" @click="viewMode = 'table'">
                  <el-icon><Grid /></el-icon>
                  表格视图
                </el-button>
                <el-button :type="viewMode === 'card' ? 'primary' : ''" @click="viewMode = 'card'">
                  <el-icon><List /></el-icon>
                  卡片视图
                </el-button>
              </el-button-group>
            </div>
          </div>
        </template>

        <!-- 表格视图 -->
        <el-table
          v-if="viewMode === 'table'"
          v-loading="loading"
          :data="groupBuyings"
          stripe
          border
          @selection-change="handleSelectionChange"
        >
          <el-table-column type="selection" width="55" />
          <el-table-column prop="group_buying_id" label="合买ID" width="120" />
          <el-table-column prop="creator.username" label="创建者" width="120" />
          <el-table-column prop="title" label="标题" min-width="200" show-overflow-tooltip />
          <el-table-column prop="total_amount" label="总金额" width="120">
            <template #default="{ row }">
              <span class="amount">¥{{ row.total_amount }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="current_amount" label="已筹金额" width="120">
            <template #default="{ row }">
              <span class="amount">¥{{ row.current_amount }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="member_count" label="参与人数" width="100" />
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="getStatusType(row.status)">
                {{ getStatusText(row.status) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="created_at" label="创建时间" width="180">
            <template #default="{ row }">
              {{ formatDateTime(row.created_at) }}
            </template>
          </el-table-column>
          <el-table-column prop="expires_at" label="截止时间" width="180">
            <template #default="{ row }">
              {{ formatDateTime(row.expires_at) }}
            </template>
          </el-table-column>
          <el-table-column label="操作" width="200" fixed="right">
            <template #default="{ row }">
              <el-button size="small" @click="viewDetail(row)">
                <el-icon><View /></el-icon>
                查看
              </el-button>
              <el-button
                v-if="row.status === 'active'"
                size="small"
                type="warning"
                @click="cancelGroupBuying(row)"
              >
                <el-icon><Close /></el-icon>
                取消
              </el-button>
            </template>
          </el-table-column>
        </el-table>

        <!-- 卡片视图 -->
        <div v-else class="card-view">
          <div v-loading="loading" class="card-grid">
            <el-card
              v-for="item in groupBuyings"
              :key="item.group_buying_id"
              class="group-buying-card"
              shadow="hover"
            >
              <template #header>
                <div class="card-header">
                  <span class="card-title">{{ item.title }}</span>
                  <el-tag :type="getStatusType(item.status)">
                    {{ getStatusText(item.status) }}
                  </el-tag>
                </div>
              </template>
              
              <div class="card-content">
                <div class="info-row">
                  <span class="label">合买ID:</span>
                  <span class="value">{{ item.group_buying_id }}</span>
                </div>
                <div class="info-row">
                  <span class="label">创建者:</span>
                  <span class="value">{{ item.creator.username }}</span>
                </div>
                <div class="info-row">
                  <span class="label">总金额:</span>
                  <span class="value amount">¥{{ item.total_amount }}</span>
                </div>
                <div class="info-row">
                  <span class="label">已筹金额:</span>
                  <span class="value amount">¥{{ item.current_amount }}</span>
                </div>
                <div class="info-row">
                  <span class="label">参与人数:</span>
                  <span class="value">{{ item.member_count }}</span>
                </div>
                <div class="info-row">
                  <span class="label">创建时间:</span>
                  <span class="value">{{ formatDateTime(item.created_at) }}</span>
                </div>
                <div class="info-row">
                  <span class="label">截止时间:</span>
                  <span class="value">{{ formatDateTime(item.expires_at) }}</span>
                </div>
                
                <!-- 进度条 -->
                <div class="progress-section">
                  <div class="progress-info">
                    <span>筹款进度</span>
                    <span>{{ Math.round((item.current_amount / item.total_amount) * 100) }}%</span>
                  </div>
                  <el-progress
                    :percentage="Math.round((item.current_amount / item.total_amount) * 100)"
                    :color="getProgressColor(item.current_amount, item.total_amount)"
                  />
                </div>
              </div>
              
              <template #footer>
                <div class="card-actions">
                  <el-button size="small" @click="viewDetail(item)">
                    <el-icon><View /></el-icon>
                    查看详情
                  </el-button>
                  <el-button
                    v-if="item.status === 'active'"
                    size="small"
                    type="warning"
                    @click="cancelGroupBuying(item)"
                  >
                    <el-icon><Close /></el-icon>
                    取消合买
                  </el-button>
                </div>
              </template>
            </el-card>
          </div>
        </div>

        <!-- 分页 -->
        <div class="pagination-section">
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
    </div>

    <!-- 详情对话框 -->
    <el-dialog
      v-model="detailDialogVisible"
      title="合买详情"
      width="800px"
      :close-on-click-modal="false"
    >
      <div v-if="selectedGroupBuying" class="detail-content">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="合买ID">
            {{ selectedGroupBuying.group_buying_id }}
          </el-descriptions-item>
          <el-descriptions-item label="标题">
            {{ selectedGroupBuying.title }}
          </el-descriptions-item>
          <el-descriptions-item label="创建者">
            {{ selectedGroupBuying.creator.username }}
          </el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="getStatusType(selectedGroupBuying.status)">
              {{ getStatusText(selectedGroupBuying.status) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="总金额">
            <span class="amount">¥{{ selectedGroupBuying.total_amount }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="已筹金额">
            <span class="amount">¥{{ selectedGroupBuying.current_amount }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="参与人数">
            {{ selectedGroupBuying.member_count }}
          </el-descriptions-item>
          <el-descriptions-item label="创建时间">
            {{ formatDateTime(selectedGroupBuying.created_at) }}
          </el-descriptions-item>
          <el-descriptions-item label="截止时间">
            {{ formatDateTime(selectedGroupBuying.expires_at) }}
          </el-descriptions-item>
          <el-descriptions-item label="描述" :span="2">
            {{ selectedGroupBuying.description || '无' }}
          </el-descriptions-item>
        </el-descriptions>

        <!-- 参与成员 -->
        <div class="members-section">
          <h4>参与成员</h4>
          <el-table :data="selectedGroupBuying.members" stripe>
            <el-table-column prop="user.username" label="用户名" />
            <el-table-column prop="amount" label="参与金额">
              <template #default="{ row }">
                <span class="amount">¥{{ row.amount }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="joined_at" label="参与时间">
              <template #default="{ row }">
                {{ formatDateTime(row.joined_at) }}
              </template>
            </el-table-column>
          </el-table>
        </div>
      </div>
    </el-dialog>

    <!-- 取消合买对话框 -->
    <el-dialog
      v-model="cancelDialogVisible"
      title="取消合买"
      width="400px"
      :close-on-click-modal="false"
    >
      <el-form :model="cancelForm" label-width="80px">
        <el-form-item label="取消原因">
          <el-input
            v-model="cancelForm.reason"
            type="textarea"
            :rows="3"
            placeholder="请输入取消原因"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="cancelDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmCancel">确认取消</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useAdminStore } from '@/stores/admin'
import { formatDateTime } from '@/utils/format'

const adminStore = useAdminStore()

// 响应式数据
const loading = ref(false)
const viewMode = ref('table')
const detailDialogVisible = ref(false)
const cancelDialogVisible = ref(false)
const selectedGroupBuying = ref(null)
const selectedRows = ref([])

// 搜索表单
const searchForm = reactive({
  group_buying_id: '',
  creator: '',
  status: '',
  date_range: []
})

// 取消表单
const cancelForm = reactive({
  reason: ''
})

// 分页
const pagination = reactive({
  page: 1,
  size: 20,
  total: 0
})

// 计算属性
const groupBuyings = computed(() => adminStore.groupBuyings)

// 方法
const getStatusType = (status: string) => {
  const statusMap = {
    active: 'success',
    completed: 'info',
    cancelled: 'danger',
    expired: 'warning'
  }
  return statusMap[status] || 'info'
}

const getStatusText = (status: string) => {
  const statusMap = {
    active: '进行中',
    completed: '已完成',
    cancelled: '已取消',
    expired: '已过期'
  }
  return statusMap[status] || status
}

const getProgressColor = (current: number, total: number) => {
  const percentage = (current / total) * 100
  if (percentage >= 100) return '#67c23a'
  if (percentage >= 80) return '#e6a23c'
  if (percentage >= 50) return '#409eff'
  return '#f56c6c'
}

const loadData = async () => {
  try {
    loading.value = true
    const params = {
      page: pagination.page,
      size: pagination.size,
      ...searchForm
    }
    
    if (searchForm.date_range && searchForm.date_range.length === 2) {
      params.start_date = searchForm.date_range[0]
      params.end_date = searchForm.date_range[1]
    }
    
    await adminStore.getGroupBuyings(params)
    pagination.total = adminStore.groupBuyings.length
  } catch (error) {
    ElMessage.error('加载数据失败')
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  pagination.page = 1
  loadData()
}

const resetSearch = () => {
  Object.assign(searchForm, {
    group_buying_id: '',
    creator: '',
    status: '',
    date_range: []
  })
  pagination.page = 1
  loadData()
}

const handleSelectionChange = (selection: any[]) => {
  selectedRows.value = selection
}

const handleSizeChange = (size: number) => {
  pagination.size = size
  pagination.page = 1
  loadData()
}

const handlePageChange = (page: number) => {
  pagination.page = page
  loadData()
}

const refreshData = () => {
  loadData()
}

const exportData = async () => {
  try {
    await adminStore.exportGroupBuyings(searchForm)
  } catch (error) {
    ElMessage.error('导出失败')
  }
}

const viewDetail = (item: any) => {
  selectedGroupBuying.value = item
  detailDialogVisible.value = true
}

const cancelGroupBuying = (item: any) => {
  selectedGroupBuying.value = item
  cancelForm.reason = ''
  cancelDialogVisible.value = true
}

const confirmCancel = async () => {
  try {
    await adminStore.cancelGroupBuying(
      selectedGroupBuying.value.group_buying_id,
      cancelForm.reason
    )
    cancelDialogVisible.value = false
    loadData()
  } catch (error) {
    ElMessage.error('取消合买失败')
  }
}

// 生命周期
onMounted(() => {
  loadData()
})
</script>

<style scoped>
.group-buying-view {
  padding: 20px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.header-left h2 {
  margin: 0 0 5px 0;
  color: #303133;
}

.header-left p {
  margin: 0;
  color: #909399;
  font-size: 14px;
}

.search-section {
  margin-bottom: 20px;
}

.table-section {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-actions {
  display: flex;
  gap: 10px;
}

.amount {
  color: #e6a23c;
  font-weight: bold;
}

.pagination-section {
  margin-top: 20px;
  text-align: right;
}

/* 卡片视图样式 */
.card-view {
  margin-top: 20px;
}

.card-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(400px, 1fr));
  gap: 20px;
}

.group-buying-card {
  transition: all 0.3s ease;
}

.group-buying-card:hover {
  transform: translateY(-2px);
}

.card-title {
  font-weight: bold;
  color: #303133;
}

.card-content {
  padding: 10px 0;
}

.info-row {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
  font-size: 14px;
}

.info-row .label {
  color: #909399;
  font-weight: 500;
}

.info-row .value {
  color: #303133;
}

.progress-section {
  margin-top: 15px;
  padding-top: 15px;
  border-top: 1px solid #ebeef5;
}

.progress-info {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
  font-size: 14px;
  color: #606266;
}

.card-actions {
  display: flex;
  gap: 10px;
  justify-content: flex-end;
}

/* 详情对话框样式 */
.detail-content {
  max-height: 600px;
  overflow-y: auto;
}

.members-section {
  margin-top: 20px;
}

.members-section h4 {
  margin: 0 0 15px 0;
  color: #303133;
  font-size: 16px;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .group-buying-view {
    padding: 10px;
  }
  
  .page-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 15px;
  }
  
  .card-grid {
    grid-template-columns: 1fr;
  }
  
  .header-actions {
    flex-direction: column;
    width: 100%;
  }
}
</style>
