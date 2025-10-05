<template>
  <div class="users-view">
    <!-- 页面标题 -->
    <div class="page-header">
      <h2>用户管理</h2>
      <p>管理系统用户信息</p>
    </div>
    
    <!-- 搜索和筛选 -->
    <el-card class="search-card">
      <el-form :model="searchForm" inline>
        <el-form-item label="用户名">
          <el-input 
            v-model="searchForm.username" 
            placeholder="请输入用户名"
            clearable
          />
        </el-form-item>
        <el-form-item label="邮箱">
          <el-input 
            v-model="searchForm.email" 
            placeholder="请输入邮箱"
            clearable
          />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="searchForm.is_active" placeholder="请选择状态" clearable>
            <el-option label="活跃" value="true" />
            <el-option label="非活跃" value="false" />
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
    </el-card>
    
    <!-- 用户列表 -->
    <el-card class="table-card">
      <template #header>
        <div class="card-header">
          <span>用户列表</span>
          <div class="header-actions">
            <el-button type="primary" @click="handleExport">
              <el-icon><Download /></el-icon>
              导出
            </el-button>
            <el-button type="success" @click="handleCreate">
              <el-icon><Plus /></el-icon>
              创建用户
            </el-button>
          </div>
        </div>
      </template>
      
      <el-table 
        :data="users" 
        v-loading="loading"
        stripe
        @selection-change="handleSelectionChange"
      >
        <el-table-column type="selection" width="55" />
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column label="头像" width="80">
          <template #default="{ row }">
            <el-avatar :src="row.avatar" :size="40">
              {{ row.nickname?.charAt(0) || row.username?.charAt(0) }}
            </el-avatar>
          </template>
        </el-table-column>
        <el-table-column prop="username" label="用户名" width="120" />
        <el-table-column prop="nickname" label="昵称" width="120" />
        <el-table-column prop="email" label="邮箱" width="200" show-overflow-tooltip />
        <el-table-column prop="money" label="余额" width="100">
          <template #default="{ row }">
            ¥{{ row.money }}
          </template>
        </el-table-column>
        <el-table-column prop="score" label="积分" width="80" />
        <el-table-column label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'danger'" size="small">
              {{ row.is_active ? '活跃' : '非活跃' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="date_joined" label="注册时间" width="160">
          <template #default="{ row }">
            {{ formatTime(row.date_joined) }}
          </template>
        </el-table-column>
        <el-table-column prop="last_login_time" label="最后登录" width="160">
          <template #default="{ row }">
            {{ row.last_login_time ? formatTime(row.last_login_time) : '从未登录' }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" size="small" @click="handleView(row)">
              <el-icon><View /></el-icon>
              查看
            </el-button>
            <el-button type="warning" size="small" @click="handleEdit(row)">
              <el-icon><Edit /></el-icon>
              编辑
            </el-button>
            <el-button 
              type="danger" 
              size="small" 
              @click="handleToggleStatus(row)"
            >
              <el-icon>
                <component :is="row.is_active ? 'Lock' : 'Unlock'" />
              </el-icon>
              {{ row.is_active ? '禁用' : '启用' }}
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      
      <!-- 分页 -->
      <div class="pagination-container">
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
    
    <!-- 用户详情对话框 -->
    <el-dialog 
      v-model="detailDialogVisible" 
      :title="`用户详情 - ${selectedUser?.username}`"
      width="800px"
    >
      <div v-if="selectedUser" class="user-detail">
        <el-row :gutter="20">
          <el-col :span="8">
            <div class="user-avatar">
              <el-avatar :src="selectedUser.avatar" :size="120">
                {{ selectedUser.nickname?.charAt(0) || selectedUser.username?.charAt(0) }}
              </el-avatar>
            </div>
          </el-col>
          <el-col :span="16">
            <el-descriptions :column="2" border>
              <el-descriptions-item label="用户名">{{ selectedUser.username }}</el-descriptions-item>
              <el-descriptions-item label="昵称">{{ selectedUser.nickname }}</el-descriptions-item>
              <el-descriptions-item label="邮箱">{{ selectedUser.email }}</el-descriptions-item>
              <el-descriptions-item label="性别">{{ selectedUser.gender || '未设置' }}</el-descriptions-item>
              <el-descriptions-item label="生日">{{ selectedUser.birthday || '未设置' }}</el-descriptions-item>
              <el-descriptions-item label="余额">¥{{ selectedUser.money }}</el-descriptions-item>
              <el-descriptions-item label="积分">{{ selectedUser.score }}</el-descriptions-item>
              <el-descriptions-item label="状态">
                <el-tag :type="selectedUser.is_active ? 'success' : 'danger'">
                  {{ selectedUser.is_active ? '活跃' : '非活跃' }}
                </el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="注册时间">{{ formatTime(selectedUser.date_joined) }}</el-descriptions-item>
              <el-descriptions-item label="最后登录">
                {{ selectedUser.last_login_time ? formatTime(selectedUser.last_login_time) : '从未登录' }}
              </el-descriptions-item>
              <el-descriptions-item label="最后登录IP">{{ selectedUser.last_login_ip || '未知' }}</el-descriptions-item>
              <el-descriptions-item label="注册IP">{{ selectedUser.join_ip || '未知' }}</el-descriptions-item>
            </el-descriptions>
          </el-col>
        </el-row>
        
        <!-- 合买统计 -->
        <div class="user-stats" v-if="selectedUser.group_buying_stats">
          <h4>合买统计</h4>
          <el-row :gutter="20">
            <el-col :span="6">
              <div class="stat-item">
                <div class="stat-value">{{ selectedUser.group_buying_stats.created_count }}</div>
                <div class="stat-label">发起合买</div>
              </div>
            </el-col>
            <el-col :span="6">
              <div class="stat-item">
                <div class="stat-value">{{ selectedUser.group_buying_stats.participated_count }}</div>
                <div class="stat-label">参与合买</div>
              </div>
            </el-col>
            <el-col :span="6">
              <div class="stat-item">
                <div class="stat-value">{{ selectedUser.group_buying_stats.win_rate.toFixed(2) }}%</div>
                <div class="stat-label">中奖率</div>
              </div>
            </el-col>
            <el-col :span="6">
              <div class="stat-item">
                <div class="stat-value">¥{{ selectedUser.group_buying_stats.total_winning }}</div>
                <div class="stat-label">总中奖</div>
              </div>
            </el-col>
          </el-row>
        </div>
      </div>
    </el-dialog>
    
    <!-- 创建/编辑用户对话框 -->
    <el-dialog 
      v-model="editDialogVisible" 
      :title="isEdit ? '编辑用户' : '创建用户'"
      width="600px"
    >
      <el-form 
        ref="editFormRef"
        :model="editForm" 
        :rules="editRules"
        label-width="100px"
      >
        <el-form-item label="用户名" prop="username">
          <el-input v-model="editForm.username" :disabled="isEdit" />
        </el-form-item>
        <el-form-item label="昵称" prop="nickname">
          <el-input v-model="editForm.nickname" />
        </el-form-item>
        <el-form-item label="邮箱" prop="email">
          <el-input v-model="editForm.email" />
        </el-form-item>
        <el-form-item label="密码" prop="password" v-if="!isEdit">
          <el-input v-model="editForm.password" type="password" show-password />
        </el-form-item>
        <el-form-item label="性别">
          <el-select v-model="editForm.gender" placeholder="请选择性别">
            <el-option label="男" value="male" />
            <el-option label="女" value="female" />
            <el-option label="其他" value="other" />
          </el-select>
        </el-form-item>
        <el-form-item label="生日">
          <el-date-picker 
            v-model="editForm.birthday" 
            type="date" 
            placeholder="请选择生日"
            format="YYYY-MM-DD"
            value-format="YYYY-MM-DD"
          />
        </el-form-item>
        <el-form-item label="余额">
          <el-input-number v-model="editForm.money" :min="0" :precision="2" />
        </el-form-item>
        <el-form-item label="积分">
          <el-input-number v-model="editForm.score" :min="0" />
        </el-form-item>
        <el-form-item label="状态">
          <el-switch v-model="editForm.is_active" />
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="editDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSave" :loading="saving">
          {{ isEdit ? '更新' : '创建' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Search, Refresh, Download, Plus, View, Edit, Lock, Unlock
} from '@element-plus/icons-vue'
import { useAdminStore } from '@/stores/admin'
import { formatTime } from '@/utils/date'

const adminStore = useAdminStore()

// 响应式数据
const loading = ref(false)
const saving = ref(false)
const users = ref([])
const selectedUsers = ref([])
const selectedUser = ref(null)
const detailDialogVisible = ref(false)
const editDialogVisible = ref(false)
const isEdit = ref(false)

// 搜索表单
const searchForm = reactive({
  username: '',
  email: '',
  is_active: ''
})

// 分页
const pagination = reactive({
  page: 1,
  size: 20,
  total: 0
})

// 编辑表单
const editForm = reactive({
  username: '',
  nickname: '',
  email: '',
  password: '',
  gender: '',
  birthday: '',
  money: 0,
  score: 0,
  is_active: true
})

const editFormRef = ref()

// 表单验证规则
const editRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 20, message: '用户名长度在 3 到 20 个字符', trigger: 'blur' }
  ],
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码长度不能少于 6 个字符', trigger: 'blur' }
  ]
}

// 方法
const loadUsers = async () => {
  try {
    loading.value = true
    const params = {
      page: pagination.page,
      size: pagination.size,
      ...searchForm
    }
    
    const response = await adminStore.getUsers(params)
    users.value = response.data.users
    pagination.total = response.data.total
  } catch (error) {
    ElMessage.error('加载用户列表失败')
    console.error('加载用户列表失败:', error)
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  pagination.page = 1
  loadUsers()
}

const handleReset = () => {
  Object.assign(searchForm, {
    username: '',
    email: '',
    is_active: ''
  })
  pagination.page = 1
  loadUsers()
}

const handleSizeChange = (size: number) => {
  pagination.size = size
  pagination.page = 1
  loadUsers()
}

const handlePageChange = (page: number) => {
  pagination.page = page
  loadUsers()
}

const handleSelectionChange = (selection: any[]) => {
  selectedUsers.value = selection
}

const handleView = (user: any) => {
  selectedUser.value = user
  detailDialogVisible.value = true
}

const handleEdit = (user: any) => {
  isEdit.value = true
  Object.assign(editForm, {
    username: user.username,
    nickname: user.nickname,
    email: user.email,
    password: '',
    gender: user.gender,
    birthday: user.birthday,
    money: user.money,
    score: user.score,
    is_active: user.is_active
  })
  editDialogVisible.value = true
}

const handleCreate = () => {
  isEdit.value = false
  Object.assign(editForm, {
    username: '',
    nickname: '',
    email: '',
    password: '',
    gender: '',
    birthday: '',
    money: 0,
    score: 0,
    is_active: true
  })
  editDialogVisible.value = true
}

const handleSave = async () => {
  try {
    await editFormRef.value.validate()
    saving.value = true
    
    if (isEdit.value) {
      // 更新用户
      await adminStore.updateUser(selectedUser.value.id, editForm)
      ElMessage.success('用户更新成功')
    } else {
      // 创建用户
      await adminStore.createUser(editForm)
      ElMessage.success('用户创建成功')
    }
    
    editDialogVisible.value = false
    loadUsers()
  } catch (error) {
    ElMessage.error(isEdit.value ? '用户更新失败' : '用户创建失败')
    console.error('保存用户失败:', error)
  } finally {
    saving.value = false
  }
}

const handleToggleStatus = async (user: any) => {
  try {
    const action = user.is_active ? '禁用' : '启用'
    await ElMessageBox.confirm(
      `确定要${action}用户 "${user.username}" 吗？`,
      '确认操作',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    await adminStore.updateUser(user.id, { is_active: !user.is_active })
    ElMessage.success(`用户${action}成功`)
    loadUsers()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('操作失败')
      console.error('切换用户状态失败:', error)
    }
  }
}

const handleExport = () => {
  ElMessage.info('导出功能开发中')
}

// 生命周期
onMounted(() => {
  loadUsers()
})
</script>

<style scoped>
.users-view {
  padding: 0;
}

.page-header {
  margin-bottom: 20px;
}

.page-header h2 {
  margin: 0 0 8px 0;
  font-size: 24px;
  color: #333;
}

.page-header p {
  margin: 0;
  color: #666;
  font-size: 14px;
}

.search-card {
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

.header-actions {
  display: flex;
  gap: 8px;
}

.pagination-container {
  margin-top: 20px;
  display: flex;
  justify-content: center;
}

.user-detail {
  padding: 20px 0;
}

.user-avatar {
  text-align: center;
  margin-bottom: 20px;
}

.user-stats {
  margin-top: 30px;
  padding-top: 20px;
  border-top: 1px solid #e8e8e8;
}

.user-stats h4 {
  margin: 0 0 20px 0;
  color: #333;
}

.stat-item {
  text-align: center;
  padding: 16px;
  background: #f8f9fa;
  border-radius: 8px;
}

.stat-value {
  font-size: 24px;
  font-weight: bold;
  color: #1890ff;
  margin-bottom: 8px;
}

.stat-label {
  font-size: 14px;
  color: #666;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .search-card .el-form {
    flex-direction: column;
  }
  
  .search-card .el-form-item {
    margin-right: 0;
    margin-bottom: 16px;
  }
  
  .card-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 16px;
  }
  
  .header-actions {
    width: 100%;
    justify-content: flex-end;
  }
  
  .el-table {
    font-size: 12px;
  }
  
  .user-detail .el-row {
    flex-direction: column;
  }
  
  .user-detail .el-col {
    margin-bottom: 20px;
  }
}
</style>
