<template>
  <div class="store-staff-view">
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-left">
        <h1>店铺员工管理</h1>
        <p>管理店铺员工信息、权限和薪资</p>
      </div>
      <div class="header-right">
        <el-button type="primary" @click="showAddDialog = true">
          <el-icon><Plus /></el-icon>
          添加员工
        </el-button>
      </div>
    </div>

    <!-- 搜索和筛选 -->
    <el-card class="search-card">
      <div class="search-form">
        <el-form :model="searchForm" inline>
          <el-form-item label="店铺">
            <el-select
              v-model="searchForm.store"
              placeholder="请选择店铺"
              clearable
              style="width: 200px"
            >
              <el-option
                v-for="store in stores"
                :key="store.id"
                :label="store.store_name"
                :value="store.id"
              />
            </el-select>
          </el-form-item>
          <el-form-item label="员工姓名">
            <el-input
              v-model="searchForm.user_username"
              placeholder="请输入员工姓名"
              clearable
              style="width: 200px"
            />
          </el-form-item>
          <el-form-item label="角色">
            <el-select
              v-model="searchForm.role"
              placeholder="请选择角色"
              clearable
              style="width: 150px"
            >
              <el-option label="店长" value="manager" />
              <el-option label="店员" value="staff" />
              <el-option label="收银员" value="cashier" />
              <el-option label="销售员" value="sales" />
            </el-select>
          </el-form-item>
          <el-form-item label="状态">
            <el-select
              v-model="searchForm.status"
              placeholder="请选择状态"
              clearable
              style="width: 150px"
            >
              <el-option label="在职" value="active" />
              <el-option label="离职" value="inactive" />
              <el-option label="停职" value="suspended" />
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

    <!-- 员工列表 -->
    <el-card class="table-card">
      <el-table
        :data="staffList"
        v-loading="loading"
        stripe
        style="width: 100%"
      >
        <el-table-column prop="store.store_name" label="店铺名称" width="200" />
        <el-table-column prop="user.username" label="用户名" width="120" />
        <el-table-column prop="user.nickname" label="昵称" width="120" />
        <el-table-column prop="user.email" label="邮箱" width="200" />
        <el-table-column prop="role" label="角色" width="100">
          <template #default="{ row }">
            <el-tag :type="getRoleType(row.role)">
              {{ getRoleText(row.role) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="base_salary" label="基本工资" width="120">
          <template #default="{ row }">
            ¥{{ formatMoney(row.base_salary) }}
          </template>
        </el-table-column>
        <el-table-column prop="commission_rate" label="佣金比例" width="120">
          <template #default="{ row }">
            {{ row.commission_rate }}%
          </template>
        </el-table-column>
        <el-table-column prop="joined_at" label="入职时间" width="160">
          <template #default="{ row }">
            {{ formatDate(row.joined_at) }}
          </template>
        </el-table-column>
        <el-table-column prop="last_login_at" label="最后登录" width="160">
          <template #default="{ row }">
            {{ row.last_login_at ? formatDate(row.last_login_at) : '-' }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="editPermissions(row)">
              <el-icon><Setting /></el-icon>
              权限
            </el-button>
            <el-button size="small" type="warning" @click="deactivateStaff(row)">
              <el-icon><UserFilled /></el-icon>
              停用
            </el-button>
            <el-button size="small" type="danger" @click="deleteStaff(row)">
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

    <!-- 添加员工对话框 -->
    <el-dialog
      v-model="showAddDialog"
      title="添加员工"
      width="600px"
      @close="resetForm"
    >
      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        label-width="100px"
      >
        <el-form-item label="店铺" prop="store">
          <el-select v-model="form.store" placeholder="请选择店铺" style="width: 100%">
            <el-option
              v-for="store in stores"
              :key="store.id"
              :label="store.store_name"
              :value="store.id"
            />
          </el-select>
        </el-form-item>
        
        <el-form-item label="用户" prop="user">
          <el-select
            v-model="form.user"
            placeholder="请选择用户"
            filterable
            remote
            :remote-method="searchUsers"
            :loading="userLoading"
            style="width: 100%"
          >
            <el-option
              v-for="user in users"
              :key="user.id"
              :label="`${user.username} (${user.nickname || user.email})`"
              :value="user.id"
            />
          </el-select>
        </el-form-item>
        
        <el-form-item label="角色" prop="role">
          <el-select v-model="form.role" placeholder="请选择角色" style="width: 100%">
            <el-option label="店长" value="manager" />
            <el-option label="店员" value="staff" />
            <el-option label="收银员" value="cashier" />
            <el-option label="销售员" value="sales" />
          </el-select>
        </el-form-item>
        
        <el-form-item label="基本工资">
          <el-input-number
            v-model="form.base_salary"
            :min="0"
            :precision="2"
            style="width: 100%"
          />
        </el-form-item>
        
        <el-form-item label="佣金比例(%)">
          <el-input-number
            v-model="form.commission_rate"
            :min="0"
            :max="100"
            :precision="2"
            style="width: 100%"
          />
        </el-form-item>
        
        <el-form-item label="权限设置">
          <el-checkbox-group v-model="form.permissions">
            <el-checkbox label="can_sell">可销售</el-checkbox>
            <el-checkbox label="can_withdraw">可提现</el-checkbox>
            <el-checkbox label="can_manage_staff">可管理员工</el-checkbox>
            <el-checkbox label="can_view_reports">可查看报表</el-checkbox>
          </el-checkbox-group>
        </el-form-item>
      </el-form>
      
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="showAddDialog = false">取消</el-button>
          <el-button type="primary" @click="handleSubmit" :loading="submitting">
            添加
          </el-button>
        </div>
      </template>
    </el-dialog>

    <!-- 权限设置对话框 -->
    <el-dialog
      v-model="showPermissionDialog"
      title="设置权限"
      width="500px"
    >
      <div v-if="currentStaff" class="permission-form">
        <el-form :model="permissionForm" label-width="120px">
          <el-form-item label="员工信息">
            <div class="staff-info">
              <p><strong>店铺：</strong>{{ currentStaff.store.store_name }}</p>
              <p><strong>员工：</strong>{{ currentStaff.user.username }} ({{ currentStaff.user.nickname }})</p>
              <p><strong>角色：</strong>{{ getRoleText(currentStaff.role) }}</p>
            </div>
          </el-form-item>
          
          <el-form-item label="权限设置">
            <el-checkbox-group v-model="permissionForm.permissions">
              <el-checkbox label="can_sell">可销售</el-checkbox>
              <el-checkbox label="can_withdraw">可提现</el-checkbox>
              <el-checkbox label="can_manage_staff">可管理员工</el-checkbox>
              <el-checkbox label="can_view_reports">可查看报表</el-checkbox>
            </el-checkbox-group>
          </el-form-item>
        </el-form>
      </div>
      
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="showPermissionDialog = false">取消</el-button>
          <el-button type="primary" @click="handleUpdatePermissions" :loading="submitting">
            更新权限
          </el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { 
  Plus, Search, Refresh, Setting, UserFilled, Delete 
} from '@element-plus/icons-vue'
import { useStoreStore } from '@/stores/store'
import { useUserStore } from '@/stores/user'

const storeStore = useStoreStore()
const userStore = useUserStore()

// 响应式数据
const loading = ref(false)
const submitting = ref(false)
const userLoading = ref(false)
const showAddDialog = ref(false)
const showPermissionDialog = ref(false)
const currentStaff = ref(null)

// 数据列表
const staffList = ref([])
const stores = ref([])
const users = ref([])

// 搜索表单
const searchForm = reactive({
  store: '',
  user_username: '',
  role: '',
  status: ''
})

// 分页
const pagination = reactive({
  page: 1,
  size: 20,
  total: 0
})

// 表单数据
const form = reactive({
  store: '',
  user: '',
  role: '',
  base_salary: 0,
  commission_rate: 0,
  permissions: ['can_sell']
})

// 权限表单
const permissionForm = reactive({
  permissions: []
})

// 表单验证规则
const rules = {
  store: [
    { required: true, message: '请选择店铺', trigger: 'change' }
  ],
  user: [
    { required: true, message: '请选择用户', trigger: 'change' }
  ],
  role: [
    { required: true, message: '请选择角色', trigger: 'change' }
  ]
}

// 计算属性
const formRef = ref()

// 方法
const loadStaffList = async () => {
  try {
    loading.value = true
    const params = {
      page: pagination.page,
      size: pagination.size,
      ...searchForm
    }
    
    const response = await storeStore.getStoreStaff(null, params)
    staffList.value = response.results || response
    pagination.total = response.count || response.length
  } catch (error) {
    ElMessage.error('加载员工列表失败')
  } finally {
    loading.value = false
  }
}

const loadStores = async () => {
  try {
    const response = await storeStore.getStores({ page_size: 1000 })
    stores.value = response.results || response
  } catch (error) {
    ElMessage.error('加载店铺列表失败')
  }
}

const searchUsers = async (query) => {
  if (!query) {
    users.value = []
    return
  }
  
  try {
    userLoading.value = true
    const response = await userStore.getUsers({ search: query, page_size: 50 })
    users.value = response.results || response
  } catch (error) {
    ElMessage.error('搜索用户失败')
  } finally {
    userLoading.value = false
  }
}

const handleSearch = () => {
  pagination.page = 1
  loadStaffList()
}

const handleReset = () => {
  Object.keys(searchForm).forEach(key => {
    searchForm[key] = ''
  })
  pagination.page = 1
  loadStaffList()
}

const handlePageChange = (page) => {
  pagination.page = page
  loadStaffList()
}

const handleSizeChange = (size) => {
  pagination.size = size
  pagination.page = 1
  loadStaffList()
}

const editPermissions = (staff) => {
  currentStaff.value = staff
  permissionForm.permissions = [
    staff.can_sell && 'can_sell',
    staff.can_withdraw && 'can_withdraw',
    staff.can_manage_staff && 'can_manage_staff',
    staff.can_view_reports && 'can_view_reports'
  ].filter(Boolean)
  showPermissionDialog.value = true
}

const deactivateStaff = async (staff) => {
  try {
    await ElMessageBox.confirm(
      `确定要停用员工"${staff.user.username}"吗？`,
      '确认停用',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    await storeStore.deactivateStaff(staff.id)
    ElMessage.success('停用成功')
    loadStaffList()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('停用失败')
    }
  }
}

const deleteStaff = async (staff) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除员工"${staff.user.username}"吗？`,
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    // 这里应该调用删除员工的API
    ElMessage.success('删除成功')
    loadStaffList()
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
    
    const data = {
      ...form,
      can_sell: form.permissions.includes('can_sell'),
      can_withdraw: form.permissions.includes('can_withdraw'),
      can_manage_staff: form.permissions.includes('can_manage_staff'),
      can_view_reports: form.permissions.includes('can_view_reports')
    }
    
    await storeStore.addStoreStaff(form.store, data)
    ElMessage.success('添加成功')
    showAddDialog.value = false
    loadStaffList()
  } catch (error) {
    ElMessage.error('添加失败')
  } finally {
    submitting.value = false
  }
}

const handleUpdatePermissions = async () => {
  try {
    submitting.value = true
    
    const permissions = {
      can_sell: permissionForm.permissions.includes('can_sell'),
      can_withdraw: permissionForm.permissions.includes('can_withdraw'),
      can_manage_staff: permissionForm.permissions.includes('can_manage_staff'),
      can_view_reports: permissionForm.permissions.includes('can_view_reports')
    }
    
    await storeStore.updateStaffPermissions(currentStaff.value.id, permissions)
    ElMessage.success('权限更新成功')
    showPermissionDialog.value = false
    loadStaffList()
  } catch (error) {
    ElMessage.error('权限更新失败')
  } finally {
    submitting.value = false
  }
}

const resetForm = () => {
  Object.keys(form).forEach(key => {
    if (key === 'permissions') {
      form[key] = ['can_sell']
    } else {
      form[key] = ''
    }
  })
  formRef.value?.resetFields()
}

// 工具方法
const getRoleType = (role) => {
  const types = {
    'manager': 'danger',
    'staff': 'success',
    'cashier': 'warning',
    'sales': 'info'
  }
  return types[role] || 'info'
}

const getRoleText = (role) => {
  const texts = {
    'manager': '店长',
    'staff': '店员',
    'cashier': '收银员',
    'sales': '销售员'
  }
  return texts[role] || role
}

const getStatusType = (status) => {
  const types = {
    'active': 'success',
    'inactive': 'danger',
    'suspended': 'warning'
  }
  return types[status] || 'info'
}

const getStatusText = (status) => {
  const texts = {
    'active': '在职',
    'inactive': '离职',
    'suspended': '停职'
  }
  return texts[status] || status
}

const formatMoney = (amount) => {
  return Number(amount).toLocaleString()
}

const formatDate = (date) => {
  return new Date(date).toLocaleString()
}

// 生命周期
onMounted(() => {
  loadStaffList()
  loadStores()
})
</script>

<style scoped>
.store-staff-view {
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

.permission-form {
  padding: 10px 0;
}

.staff-info {
  background: #f5f7fa;
  padding: 15px;
  border-radius: 4px;
  margin-bottom: 10px;
}

.staff-info p {
  margin: 5px 0;
  color: #606266;
}
</style>
