<template>
  <div class="logs-view">
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-left">
        <h2>操作日志</h2>
        <p>查看系统操作记录</p>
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
          <el-form-item label="操作者">
            <el-input v-model="searchForm.user" placeholder="输入用户名" clearable />
          </el-form-item>
          <el-form-item label="操作类型">
            <el-select v-model="searchForm.action_type" placeholder="选择操作类型" clearable>
              <el-option label="创建" value="create" />
              <el-option label="更新" value="update" />
              <el-option label="删除" value="delete" />
              <el-option label="登录" value="login" />
              <el-option label="登出" value="logout" />
              <el-option label="其他" value="other" />
            </el-select>
          </el-form-item>
          <el-form-item label="操作对象">
            <el-input v-model="searchForm.object_type" placeholder="输入对象类型" clearable />
          </el-form-item>
          <el-form-item label="IP地址">
            <el-input v-model="searchForm.ip_address" placeholder="输入IP地址" clearable />
          </el-form-item>
          <el-form-item label="操作时间">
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

    <!-- 统计卡片 -->
    <div class="stats-section">
      <el-row :gutter="20">
        <el-col :span="6">
          <el-card class="stat-card">
            <div class="stat-content">
              <div class="stat-icon">
                <el-icon color="#409eff"><Document /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-value">{{ stats.total_logs }}</div>
                <div class="stat-label">总日志数</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card class="stat-card">
            <div class="stat-content">
              <div class="stat-icon">
                <el-icon color="#67c23a"><User /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-value">{{ stats.active_users }}</div>
                <div class="stat-label">活跃用户</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card class="stat-card">
            <div class="stat-content">
              <div class="stat-icon">
                <el-icon color="#e6a23c"><Warning /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-value">{{ stats.error_logs }}</div>
                <div class="stat-label">错误日志</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card class="stat-card">
            <div class="stat-content">
              <div class="stat-icon">
                <el-icon color="#f56c6c"><Clock /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-value">{{ stats.today_logs }}</div>
                <div class="stat-label">今日日志</div>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </div>

    <!-- 数据表格 -->
    <div class="table-section">
      <el-card>
        <template #header>
          <div class="card-header">
            <span>日志列表</span>
            <div class="header-actions">
              <el-button-group>
                <el-button :type="viewMode === 'table' ? 'primary' : ''" @click="viewMode = 'table'">
                  <el-icon><Grid /></el-icon>
                  表格视图
                </el-button>
                <el-button :type="viewMode === 'timeline' ? 'primary' : ''" @click="viewMode = 'timeline'">
                  <el-icon><Clock /></el-icon>
                  时间线视图
                </el-button>
              </el-button-group>
            </div>
          </div>
        </template>

        <!-- 表格视图 -->
        <el-table
          v-if="viewMode === 'table'"
          v-loading="loading"
          :data="logs"
          stripe
          border
          @selection-change="handleSelectionChange"
        >
          <el-table-column type="selection" width="55" />
          <el-table-column prop="id" label="ID" width="80" />
          <el-table-column prop="user.username" label="操作者" width="120" />
          <el-table-column prop="action_type" label="操作类型" width="100">
            <template #default="{ row }">
              <el-tag :type="getActionTypeColor(row.action_type)">
                {{ getActionTypeText(row.action_type) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="object_type" label="操作对象" width="120" />
          <el-table-column prop="object_id" label="对象ID" width="100" />
          <el-table-column prop="description" label="操作描述" min-width="200" show-overflow-tooltip />
          <el-table-column prop="ip_address" label="IP地址" width="130" />
          <el-table-column prop="user_agent" label="用户代理" min-width="150" show-overflow-tooltip />
          <el-table-column prop="created_at" label="操作时间" width="180">
            <template #default="{ row }">
              {{ formatDateTime(row.created_at) }}
            </template>
          </el-table-column>
          <el-table-column label="操作" width="120" fixed="right">
            <template #default="{ row }">
              <el-button size="small" @click="viewDetail(row)">
                <el-icon><View /></el-icon>
                详情
              </el-button>
            </template>
          </el-table-column>
        </el-table>

        <!-- 时间线视图 -->
        <div v-else class="timeline-view">
          <el-timeline v-loading="loading">
            <el-timeline-item
              v-for="log in logs"
              :key="log.id"
              :timestamp="formatDateTime(log.created_at)"
              :type="getActionTypeColor(log.action_type)"
              placement="top"
            >
              <el-card>
                <div class="timeline-content">
                  <div class="timeline-header">
                    <span class="user-name">{{ log.user.username }}</span>
                    <el-tag :type="getActionTypeColor(log.action_type)" size="small">
                      {{ getActionTypeText(log.action_type) }}
                    </el-tag>
                  </div>
                  <div class="timeline-body">
                    <p class="description">{{ log.description }}</p>
                    <div class="timeline-meta">
                      <span class="meta-item">
                        <el-icon><Location /></el-icon>
                        {{ log.ip_address }}
                      </span>
                      <span v-if="log.object_type" class="meta-item">
                        <el-icon><Document /></el-icon>
                        {{ log.object_type }}
                      </span>
                      <span v-if="log.object_id" class="meta-item">
                        <el-icon><Key /></el-icon>
                        ID: {{ log.object_id }}
                      </span>
                    </div>
                  </div>
                </div>
              </el-card>
            </el-timeline-item>
          </el-timeline>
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
      title="日志详情"
      width="600px"
      :close-on-click-modal="false"
    >
      <div v-if="selectedLog" class="detail-content">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="日志ID">
            {{ selectedLog.id }}
          </el-descriptions-item>
          <el-descriptions-item label="操作者">
            {{ selectedLog.user.username }}
          </el-descriptions-item>
          <el-descriptions-item label="操作类型">
            <el-tag :type="getActionTypeColor(selectedLog.action_type)">
              {{ getActionTypeText(selectedLog.action_type) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="操作对象">
            {{ selectedLog.object_type || '无' }}
          </el-descriptions-item>
          <el-descriptions-item label="对象ID">
            {{ selectedLog.object_id || '无' }}
          </el-descriptions-item>
          <el-descriptions-item label="IP地址">
            {{ selectedLog.ip_address }}
          </el-descriptions-item>
          <el-descriptions-item label="操作时间">
            {{ formatDateTime(selectedLog.created_at) }}
          </el-descriptions-item>
          <el-descriptions-item label="用户代理" :span="2">
            {{ selectedLog.user_agent || '无' }}
          </el-descriptions-item>
          <el-descriptions-item label="操作描述" :span="2">
            {{ selectedLog.description }}
          </el-descriptions-item>
        </el-descriptions>

        <!-- 详细信息 -->
        <div v-if="selectedLog.details" class="details-section">
          <h4>详细信息</h4>
          <el-input
            v-model="selectedLog.details"
            type="textarea"
            :rows="6"
            readonly
            placeholder="无详细信息"
          />
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { useAdminStore } from '@/stores/admin'
import { formatDateTime } from '@/utils/format'

const adminStore = useAdminStore()

// 响应式数据
const loading = ref(false)
const viewMode = ref('table')
const detailDialogVisible = ref(false)
const selectedLog = ref(null)
const selectedRows = ref([])

// 搜索表单
const searchForm = reactive({
  user: '',
  action_type: '',
  object_type: '',
  ip_address: '',
  date_range: []
})

// 分页
const pagination = reactive({
  page: 1,
  size: 20,
  total: 0
})

// 统计数据
const stats = reactive({
  total_logs: 0,
  active_users: 0,
  error_logs: 0,
  today_logs: 0
})

// 计算属性
const logs = computed(() => adminStore.logs)

// 方法
const getActionTypeColor = (actionType: string) => {
  const colorMap = {
    create: 'success',
    update: 'primary',
    delete: 'danger',
    login: 'info',
    logout: 'warning',
    other: 'info'
  }
  return colorMap[actionType] || 'info'
}

const getActionTypeText = (actionType: string) => {
  const textMap = {
    create: '创建',
    update: '更新',
    delete: '删除',
    login: '登录',
    logout: '登出',
    other: '其他'
  }
  return textMap[actionType] || actionType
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
    
    await adminStore.getLogs(params)
    pagination.total = adminStore.logs.length
    
    // 加载统计数据
    await loadStats()
  } catch (error) {
    ElMessage.error('加载数据失败')
  } finally {
    loading.value = false
  }
}

const loadStats = async () => {
  try {
    // 这里应该调用统计API，暂时使用模拟数据
    Object.assign(stats, {
      total_logs: 1250,
      active_users: 45,
      error_logs: 12,
      today_logs: 89
    })
  } catch (error) {
    console.error('加载统计数据失败:', error)
  }
}

const handleSearch = () => {
  pagination.page = 1
  loadData()
}

const resetSearch = () => {
  Object.assign(searchForm, {
    user: '',
    action_type: '',
    object_type: '',
    ip_address: '',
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
    // 这里应该调用导出API
    ElMessage.success('导出功能开发中')
  } catch (error) {
    ElMessage.error('导出失败')
  }
}

const viewDetail = (log: any) => {
  selectedLog.value = log
  detailDialogVisible.value = true
}

// 生命周期
onMounted(() => {
  loadData()
})
</script>

<style scoped>
.logs-view {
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

.stats-section {
  margin-bottom: 20px;
}

.stat-card {
  transition: all 0.3s ease;
}

.stat-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.stat-content {
  display: flex;
  align-items: center;
  padding: 10px 0;
}

.stat-icon {
  margin-right: 15px;
  font-size: 24px;
}

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 24px;
  font-weight: bold;
  color: #303133;
  margin-bottom: 5px;
}

.stat-label {
  font-size: 14px;
  color: #909399;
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

.pagination-section {
  margin-top: 20px;
  text-align: right;
}

/* 时间线视图样式 */
.timeline-view {
  margin-top: 20px;
}

.timeline-content {
  padding: 10px 0;
}

.timeline-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.user-name {
  font-weight: bold;
  color: #303133;
}

.timeline-body {
  margin-bottom: 10px;
}

.description {
  margin: 0 0 10px 0;
  color: #606266;
  line-height: 1.5;
}

.timeline-meta {
  display: flex;
  gap: 15px;
  flex-wrap: wrap;
}

.meta-item {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 12px;
  color: #909399;
}

.meta-item .el-icon {
  font-size: 14px;
}

/* 详情对话框样式 */
.detail-content {
  max-height: 600px;
  overflow-y: auto;
}

.details-section {
  margin-top: 20px;
}

.details-section h4 {
  margin: 0 0 15px 0;
  color: #303133;
  font-size: 16px;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .logs-view {
    padding: 10px;
  }
  
  .page-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 15px;
  }
  
  .stats-section .el-col {
    margin-bottom: 15px;
  }
  
  .timeline-meta {
    flex-direction: column;
    gap: 8px;
  }
  
  .header-actions {
    flex-direction: column;
    width: 100%;
  }
}
</style>
