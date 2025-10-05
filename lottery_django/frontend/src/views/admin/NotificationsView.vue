<template>
  <div class="notifications-view">
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-left">
        <h2>通知管理</h2>
        <p>管理系统通知和公告</p>
      </div>
      <div class="header-right">
        <el-button type="primary" @click="showCreateDialog">
          <el-icon><Plus /></el-icon>
          创建通知
        </el-button>
        <el-button @click="refreshData">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>
    </div>

    <!-- 搜索和筛选 -->
    <div class="search-section">
      <el-card>
        <el-form :model="searchForm" inline>
          <el-form-item label="通知类型">
            <el-select v-model="searchForm.notification_type" placeholder="选择类型" clearable>
              <el-option label="系统公告" value="system" />
              <el-option label="活动通知" value="activity" />
              <el-option label="维护通知" value="maintenance" />
              <el-option label="安全提醒" value="security" />
              <el-option label="其他" value="other" />
            </el-select>
          </el-form-item>
          <el-form-item label="状态">
            <el-select v-model="searchForm.status" placeholder="选择状态" clearable>
              <el-option label="草稿" value="draft" />
              <el-option label="已发布" value="published" />
              <el-option label="已过期" value="expired" />
              <el-option label="已删除" value="deleted" />
            </el-select>
          </el-form-item>
          <el-form-item label="创建者">
            <el-input v-model="searchForm.created_by" placeholder="输入创建者用户名" clearable />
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
            <span>通知列表</span>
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
          :data="notifications"
          stripe
          border
          @selection-change="handleSelectionChange"
        >
          <el-table-column type="selection" width="55" />
          <el-table-column prop="id" label="ID" width="80" />
          <el-table-column prop="title" label="标题" min-width="200" show-overflow-tooltip />
          <el-table-column prop="notification_type" label="类型" width="120">
            <template #default="{ row }">
              <el-tag :type="getTypeColor(row.notification_type)">
                {{ getTypeText(row.notification_type) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="getStatusColor(row.status)">
                {{ getStatusText(row.status) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="priority" label="优先级" width="100">
            <template #default="{ row }">
              <el-tag :type="getPriorityColor(row.priority)">
                {{ getPriorityText(row.priority) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="created_by.username" label="创建者" width="120" />
          <el-table-column prop="created_at" label="创建时间" width="180">
            <template #default="{ row }">
              {{ formatDateTime(row.created_at) }}
            </template>
          </el-table-column>
          <el-table-column prop="expires_at" label="过期时间" width="180">
            <template #default="{ row }">
              {{ row.expires_at ? formatDateTime(row.expires_at) : '永不过期' }}
            </template>
          </el-table-column>
          <el-table-column label="操作" width="200" fixed="right">
            <template #default="{ row }">
              <el-button size="small" @click="viewDetail(row)">
                <el-icon><View /></el-icon>
                查看
              </el-button>
              <el-button
                v-if="row.status === 'draft'"
                size="small"
                type="primary"
                @click="editNotification(row)"
              >
                <el-icon><Edit /></el-icon>
                编辑
              </el-button>
              <el-button
                v-if="row.status === 'draft'"
                size="small"
                type="success"
                @click="publishNotification(row)"
              >
                <el-icon><Promotion /></el-icon>
                发布
              </el-button>
              <el-button
                v-if="row.status === 'published'"
                size="small"
                type="warning"
                @click="unpublishNotification(row)"
              >
                <el-icon><Close /></el-icon>
                下架
              </el-button>
              <el-button
                size="small"
                type="danger"
                @click="deleteNotification(row)"
              >
                <el-icon><Delete /></el-icon>
                删除
              </el-button>
            </template>
          </el-table-column>
        </el-table>

        <!-- 卡片视图 -->
        <div v-else class="card-view">
          <div v-loading="loading" class="card-grid">
            <el-card
              v-for="item in notifications"
              :key="item.id"
              class="notification-card"
              shadow="hover"
            >
              <template #header>
                <div class="card-header">
                  <span class="card-title">{{ item.title }}</span>
                  <div class="card-tags">
                    <el-tag :type="getTypeColor(item.notification_type)" size="small">
                      {{ getTypeText(item.notification_type) }}
                    </el-tag>
                    <el-tag :type="getStatusColor(item.status)" size="small">
                      {{ getStatusText(item.status) }}
                    </el-tag>
                    <el-tag :type="getPriorityColor(item.priority)" size="small">
                      {{ getPriorityText(item.priority) }}
                    </el-tag>
                  </div>
                </div>
              </template>
              
              <div class="card-content">
                <div class="content-preview">
                  {{ item.content.substring(0, 100) }}{{ item.content.length > 100 ? '...' : '' }}
                </div>
                
                <div class="card-meta">
                  <div class="meta-row">
                    <span class="label">创建者:</span>
                    <span class="value">{{ item.created_by.username }}</span>
                  </div>
                  <div class="meta-row">
                    <span class="label">创建时间:</span>
                    <span class="value">{{ formatDateTime(item.created_at) }}</span>
                  </div>
                  <div class="meta-row">
                    <span class="label">过期时间:</span>
                    <span class="value">{{ item.expires_at ? formatDateTime(item.expires_at) : '永不过期' }}</span>
                  </div>
                </div>
              </div>
              
              <template #footer>
                <div class="card-actions">
                  <el-button size="small" @click="viewDetail(item)">
                    <el-icon><View /></el-icon>
                    查看
                  </el-button>
                  <el-button
                    v-if="item.status === 'draft'"
                    size="small"
                    type="primary"
                    @click="editNotification(item)"
                  >
                    <el-icon><Edit /></el-icon>
                    编辑
                  </el-button>
                  <el-button
                    v-if="item.status === 'draft'"
                    size="small"
                    type="success"
                    @click="publishNotification(item)"
                  >
                    <el-icon><Promotion /></el-icon>
                    发布
                  </el-button>
                  <el-button
                    v-if="item.status === 'published'"
                    size="small"
                    type="warning"
                    @click="unpublishNotification(item)"
                  >
                    <el-icon><Close /></el-icon>
                    下架
                  </el-button>
                  <el-button
                    size="small"
                    type="danger"
                    @click="deleteNotification(item)"
                  >
                    <el-icon><Delete /></el-icon>
                    删除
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

    <!-- 创建/编辑通知对话框 -->
    <el-dialog
      v-model="createDialogVisible"
      :title="isEdit ? '编辑通知' : '创建通知'"
      width="800px"
      :close-on-click-modal="false"
    >
      <el-form
        ref="notificationFormRef"
        :model="notificationForm"
        :rules="notificationRules"
        label-width="100px"
      >
        <el-form-item label="通知标题" prop="title">
          <el-input v-model="notificationForm.title" placeholder="请输入通知标题" />
        </el-form-item>
        <el-form-item label="通知类型" prop="notification_type">
          <el-select v-model="notificationForm.notification_type" placeholder="选择通知类型">
            <el-option label="系统公告" value="system" />
            <el-option label="活动通知" value="activity" />
            <el-option label="维护通知" value="maintenance" />
            <el-option label="安全提醒" value="security" />
            <el-option label="其他" value="other" />
          </el-select>
        </el-form-item>
        <el-form-item label="优先级" prop="priority">
          <el-select v-model="notificationForm.priority" placeholder="选择优先级">
            <el-option label="低" value="low" />
            <el-option label="中" value="medium" />
            <el-option label="高" value="high" />
            <el-option label="紧急" value="urgent" />
          </el-select>
        </el-form-item>
        <el-form-item label="通知内容" prop="content">
          <el-input
            v-model="notificationForm.content"
            type="textarea"
            :rows="6"
            placeholder="请输入通知内容"
          />
        </el-form-item>
        <el-form-item label="过期时间">
          <el-date-picker
            v-model="notificationForm.expires_at"
            type="datetime"
            placeholder="选择过期时间（可选）"
            format="YYYY-MM-DD HH:mm:ss"
            value-format="YYYY-MM-DD HH:mm:ss"
          />
        </el-form-item>
        <el-form-item label="目标用户">
          <el-select v-model="notificationForm.target_users" multiple placeholder="选择目标用户（可选）">
            <el-option label="所有用户" value="all" />
            <el-option label="VIP用户" value="vip" />
            <el-option label="新用户" value="new" />
            <el-option label="活跃用户" value="active" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveNotification">
          {{ isEdit ? '更新' : '创建' }}
        </el-button>
      </template>
    </el-dialog>

    <!-- 详情对话框 -->
    <el-dialog
      v-model="detailDialogVisible"
      title="通知详情"
      width="600px"
      :close-on-click-modal="false"
    >
      <div v-if="selectedNotification" class="detail-content">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="通知ID">
            {{ selectedNotification.id }}
          </el-descriptions-item>
          <el-descriptions-item label="标题">
            {{ selectedNotification.title }}
          </el-descriptions-item>
          <el-descriptions-item label="类型">
            <el-tag :type="getTypeColor(selectedNotification.notification_type)">
              {{ getTypeText(selectedNotification.notification_type) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="getStatusColor(selectedNotification.status)">
              {{ getStatusText(selectedNotification.status) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="优先级">
            <el-tag :type="getPriorityColor(selectedNotification.priority)">
              {{ getPriorityText(selectedNotification.priority) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="创建者">
            {{ selectedNotification.created_by.username }}
          </el-descriptions-item>
          <el-descriptions-item label="创建时间">
            {{ formatDateTime(selectedNotification.created_at) }}
          </el-descriptions-item>
          <el-descriptions-item label="过期时间">
            {{ selectedNotification.expires_at ? formatDateTime(selectedNotification.expires_at) : '永不过期' }}
          </el-descriptions-item>
          <el-descriptions-item label="通知内容" :span="2">
            <div class="content-display">{{ selectedNotification.content }}</div>
          </el-descriptions-item>
        </el-descriptions>
      </div>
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
const createDialogVisible = ref(false)
const detailDialogVisible = ref(false)
const isEdit = ref(false)
const selectedNotification = ref(null)
const selectedRows = ref([])
const notificationFormRef = ref()

// 搜索表单
const searchForm = reactive({
  notification_type: '',
  status: '',
  created_by: '',
  date_range: []
})

// 通知表单
const notificationForm = reactive({
  title: '',
  notification_type: '',
  priority: 'medium',
  content: '',
  expires_at: '',
  target_users: []
})

// 表单验证规则
const notificationRules = {
  title: [
    { required: true, message: '请输入通知标题', trigger: 'blur' },
    { min: 1, max: 200, message: '标题长度在 1 到 200 个字符', trigger: 'blur' }
  ],
  notification_type: [
    { required: true, message: '请选择通知类型', trigger: 'change' }
  ],
  priority: [
    { required: true, message: '请选择优先级', trigger: 'change' }
  ],
  content: [
    { required: true, message: '请输入通知内容', trigger: 'blur' },
    { min: 1, max: 5000, message: '内容长度在 1 到 5000 个字符', trigger: 'blur' }
  ]
}

// 分页
const pagination = reactive({
  page: 1,
  size: 20,
  total: 0
})

// 计算属性
const notifications = computed(() => adminStore.notifications)

// 方法
const getTypeColor = (type: string) => {
  const colorMap = {
    system: 'primary',
    activity: 'success',
    maintenance: 'warning',
    security: 'danger',
    other: 'info'
  }
  return colorMap[type] || 'info'
}

const getTypeText = (type: string) => {
  const textMap = {
    system: '系统公告',
    activity: '活动通知',
    maintenance: '维护通知',
    security: '安全提醒',
    other: '其他'
  }
  return textMap[type] || type
}

const getStatusColor = (status: string) => {
  const colorMap = {
    draft: 'info',
    published: 'success',
    expired: 'warning',
    deleted: 'danger'
  }
  return colorMap[status] || 'info'
}

const getStatusText = (status: string) => {
  const textMap = {
    draft: '草稿',
    published: '已发布',
    expired: '已过期',
    deleted: '已删除'
  }
  return textMap[status] || status
}

const getPriorityColor = (priority: string) => {
  const colorMap = {
    low: 'info',
    medium: 'primary',
    high: 'warning',
    urgent: 'danger'
  }
  return colorMap[priority] || 'info'
}

const getPriorityText = (priority: string) => {
  const textMap = {
    low: '低',
    medium: '中',
    high: '高',
    urgent: '紧急'
  }
  return textMap[priority] || priority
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
    
    await adminStore.getNotifications(params)
    pagination.total = adminStore.notifications.length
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
    notification_type: '',
    status: '',
    created_by: '',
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

const showCreateDialog = () => {
  isEdit.value = false
  resetNotificationForm()
  createDialogVisible.value = true
}

const editNotification = (notification: any) => {
  isEdit.value = true
  Object.assign(notificationForm, {
    title: notification.title,
    notification_type: notification.notification_type,
    priority: notification.priority,
    content: notification.content,
    expires_at: notification.expires_at,
    target_users: notification.target_users || []
  })
  selectedNotification.value = notification
  createDialogVisible.value = true
}

const resetNotificationForm = () => {
  Object.assign(notificationForm, {
    title: '',
    notification_type: '',
    priority: 'medium',
    content: '',
    expires_at: '',
    target_users: []
  })
}

const saveNotification = async () => {
  try {
    await notificationFormRef.value.validate()
    
    if (isEdit.value) {
      await adminStore.updateNotification(selectedNotification.value.id, notificationForm)
    } else {
      await adminStore.createNotification(notificationForm)
    }
    
    createDialogVisible.value = false
    loadData()
  } catch (error) {
    ElMessage.error('保存失败')
  }
}

const publishNotification = async (notification: any) => {
  try {
    await ElMessageBox.confirm('确定要发布此通知吗？', '确认发布', {
      type: 'warning'
    })
    
    await adminStore.updateNotification(notification.id, { status: 'published' })
    ElMessage.success('通知发布成功')
    loadData()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('发布失败')
    }
  }
}

const unpublishNotification = async (notification: any) => {
  try {
    await ElMessageBox.confirm('确定要下架此通知吗？', '确认下架', {
      type: 'warning'
    })
    
    await adminStore.updateNotification(notification.id, { status: 'draft' })
    ElMessage.success('通知下架成功')
    loadData()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('下架失败')
    }
  }
}

const deleteNotification = async (notification: any) => {
  try {
    await ElMessageBox.confirm('确定要删除此通知吗？删除后无法恢复！', '确认删除', {
      type: 'warning'
    })
    
    await adminStore.deleteNotification(notification.id)
    ElMessage.success('通知删除成功')
    loadData()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

const viewDetail = (notification: any) => {
  selectedNotification.value = notification
  detailDialogVisible.value = true
}

// 生命周期
onMounted(() => {
  loadData()
})
</script>

<style scoped>
.notifications-view {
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

.notification-card {
  transition: all 0.3s ease;
}

.notification-card:hover {
  transform: translateY(-2px);
}

.card-title {
  font-weight: bold;
  color: #303133;
  margin-bottom: 10px;
}

.card-tags {
  display: flex;
  gap: 5px;
  flex-wrap: wrap;
}

.card-content {
  padding: 10px 0;
}

.content-preview {
  color: #606266;
  line-height: 1.5;
  margin-bottom: 15px;
  padding: 10px;
  background-color: #f5f7fa;
  border-radius: 4px;
}

.card-meta {
  border-top: 1px solid #ebeef5;
  padding-top: 15px;
}

.meta-row {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
  font-size: 14px;
}

.meta-row .label {
  color: #909399;
  font-weight: 500;
}

.meta-row .value {
  color: #303133;
}

.card-actions {
  display: flex;
  gap: 10px;
  justify-content: flex-end;
  flex-wrap: wrap;
}

/* 详情对话框样式 */
.detail-content {
  max-height: 600px;
  overflow-y: auto;
}

.content-display {
  white-space: pre-wrap;
  line-height: 1.6;
  color: #606266;
  padding: 10px;
  background-color: #f5f7fa;
  border-radius: 4px;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .notifications-view {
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
  
  .card-actions {
    flex-direction: column;
  }
  
  .header-actions {
    flex-direction: column;
    width: 100%;
  }
}
</style>
