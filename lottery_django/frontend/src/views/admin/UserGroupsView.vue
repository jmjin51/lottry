<template>
  <div class="user-groups-view">
    <div class="page-header">
      <h2>用户分组管理</h2>
      <el-button type="primary" @click="showCreateDialog = true">
        <el-icon><Plus /></el-icon>
        新增分组
      </el-button>
    </div>

    <!-- 搜索和筛选 -->
    <div class="search-section">
      <el-form :model="searchForm" inline>
        <el-form-item label="分组名称">
          <el-input
            v-model="searchForm.name"
            placeholder="请输入分组名称"
            clearable
            @clear="handleSearch"
            @keyup.enter="handleSearch"
          />
        </el-form-item>
        <el-form-item label="等级">
          <el-select v-model="searchForm.level" placeholder="请选择等级" clearable>
            <el-option label="铜牌" value="bronze" />
            <el-option label="银牌" value="silver" />
            <el-option label="金牌" value="gold" />
            <el-option label="白金" value="platinum" />
            <el-option label="钻石" value="diamond" />
            <el-option label="VIP" value="vip" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="searchForm.status" placeholder="请选择状态" clearable>
            <el-option label="启用" value="active" />
            <el-option label="禁用" value="inactive" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch">搜索</el-button>
          <el-button @click="handleReset">重置</el-button>
        </el-form-item>
      </el-form>
    </div>

    <!-- 数据表格 -->
    <div class="table-section">
      <el-table
        v-loading="loading"
        :data="groups"
        stripe
        border
        style="width: 100%"
      >
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="name" label="分组名称" min-width="120" />
        <el-table-column prop="level" label="等级" width="100">
          <template #default="{ row }">
            <el-tag :type="getLevelTagType(row.level)">
              {{ getLevelDisplayName(row.level) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="min_points" label="最低积分" width="100" />
        <el-table-column prop="max_points" label="最高积分" width="100" />
        <el-table-column prop="discount_rate" label="折扣率(%)" width="100" />
        <el-table-column prop="bonus_rate" label="奖金加成(%)" width="120" />
        <el-table-column prop="withdraw_limit" label="提现限额" width="120" />
        <el-table-column prop="status" label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.status === 'active' ? 'success' : 'danger'">
              {{ row.status === 'active' ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="160" />
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="handleEdit(row)">编辑</el-button>
            <el-button size="small" @click="handleViewMembers(row)">查看成员</el-button>
            <el-button
              size="small"
              :type="row.status === 'active' ? 'warning' : 'success'"
              @click="handleToggleStatus(row)"
            >
              {{ row.status === 'active' ? '禁用' : '启用' }}
            </el-button>
            <el-button size="small" type="danger" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-section">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.size"
          :total="pagination.total"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handlePageChange"
        />
      </div>
    </div>

    <!-- 创建/编辑对话框 -->
    <el-dialog
      v-model="showCreateDialog"
      :title="editingGroup ? '编辑分组' : '新增分组'"
      width="600px"
      @close="handleDialogClose"
    >
      <el-form
        ref="formRef"
        :model="formData"
        :rules="formRules"
        label-width="120px"
      >
        <el-form-item label="分组名称" prop="name">
          <el-input v-model="formData.name" placeholder="请输入分组名称" />
        </el-form-item>
        <el-form-item label="等级" prop="level">
          <el-select v-model="formData.level" placeholder="请选择等级">
            <el-option label="铜牌" value="bronze" />
            <el-option label="银牌" value="silver" />
            <el-option label="金牌" value="gold" />
            <el-option label="白金" value="platinum" />
            <el-option label="钻石" value="diamond" />
            <el-option label="VIP" value="vip" />
          </el-select>
        </el-form-item>
        <el-form-item label="分组描述" prop="description">
          <el-input
            v-model="formData.description"
            type="textarea"
            :rows="3"
            placeholder="请输入分组描述"
          />
        </el-form-item>
        <el-form-item label="最低积分" prop="min_points">
          <el-input-number
            v-model="formData.min_points"
            :min="0"
            placeholder="最低积分要求"
          />
        </el-form-item>
        <el-form-item label="最高积分" prop="max_points">
          <el-input-number
            v-model="formData.max_points"
            :min="0"
            placeholder="最高积分限制"
          />
        </el-form-item>
        <el-form-item label="升级积分" prop="upgrade_points">
          <el-input-number
            v-model="formData.upgrade_points"
            :min="0"
            placeholder="升级所需积分"
          />
        </el-form-item>
        <el-form-item label="折扣率(%)" prop="discount_rate">
          <el-input-number
            v-model="formData.discount_rate"
            :min="0"
            :max="100"
            :precision="2"
            placeholder="折扣率"
          />
        </el-form-item>
        <el-form-item label="奖金加成(%)" prop="bonus_rate">
          <el-input-number
            v-model="formData.bonus_rate"
            :min="0"
            :max="100"
            :precision="2"
            placeholder="奖金加成"
          />
        </el-form-item>
        <el-form-item label="提现限额" prop="withdraw_limit">
          <el-input-number
            v-model="formData.withdraw_limit"
            :min="0"
            :precision="2"
            placeholder="提现限额"
          />
        </el-form-item>
        <el-form-item label="日投注限额" prop="daily_bet_limit">
          <el-input-number
            v-model="formData.daily_bet_limit"
            :min="0"
            :precision="2"
            placeholder="日投注限额"
          />
        </el-form-item>
        <el-form-item label="免费提现次数" prop="free_withdraw_count">
          <el-input-number
            v-model="formData.free_withdraw_count"
            :min="0"
            placeholder="免费提现次数"
          />
        </el-form-item>
        <el-form-item label="特殊权益">
          <el-checkbox v-model="formData.priority_support">优先客服</el-checkbox>
          <el-checkbox v-model="formData.exclusive_games">专属游戏</el-checkbox>
        </el-form-item>
        <el-form-item label="状态" prop="status">
          <el-radio-group v-model="formData.status">
            <el-radio value="active">启用</el-radio>
            <el-radio value="inactive">禁用</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>

    <!-- 成员列表对话框 -->
    <el-dialog
      v-model="showMembersDialog"
      title="分组成员"
      width="800px"
    >
      <el-table :data="members" stripe border>
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="username" label="用户名" min-width="120" />
        <el-table-column prop="nickname" label="昵称" min-width="120" />
        <el-table-column prop="points" label="积分" width="100" />
        <el-table-column prop="status" label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.status === 'active' ? 'success' : 'danger'">
              {{ row.status === 'active' ? '正常' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="joined_at" label="加入时间" width="160" />
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'

const userStore = useUserStore()

// 响应式数据
const loading = ref(false)
const groups = ref([])
const members = ref([])
const showCreateDialog = ref(false)
const showMembersDialog = ref(false)
const editingGroup = ref(null)
const formRef = ref()

// 搜索表单
const searchForm = reactive({
  name: '',
  level: '',
  status: ''
})

// 分页数据
const pagination = reactive({
  page: 1,
  size: 20,
  total: 0
})

// 表单数据
const formData = reactive({
  name: '',
  level: '',
  description: '',
  min_points: 0,
  max_points: null,
  upgrade_points: 1000,
  discount_rate: 0,
  bonus_rate: 0,
  withdraw_limit: 10000,
  daily_bet_limit: 50000,
  free_withdraw_count: 0,
  priority_support: false,
  exclusive_games: false,
  status: 'active'
})

// 表单验证规则
const formRules = {
  name: [
    { required: true, message: '请输入分组名称', trigger: 'blur' }
  ],
  level: [
    { required: true, message: '请选择等级', trigger: 'change' }
  ],
  min_points: [
    { required: true, message: '请输入最低积分', trigger: 'blur' }
  ]
}

// 等级标签类型映射
const getLevelTagType = (level: string) => {
  const typeMap = {
    bronze: '',
    silver: 'info',
    gold: 'warning',
    platinum: 'success',
    diamond: 'danger',
    vip: 'danger'
  }
  return typeMap[level] || ''
}

// 等级显示名称映射
const getLevelDisplayName = (level: string) => {
  const nameMap = {
    bronze: '铜牌',
    silver: '银牌',
    gold: '金牌',
    platinum: '白金',
    diamond: '钻石',
    vip: 'VIP'
  }
  return nameMap[level] || level
}

// 方法
const loadGroups = async () => {
  try {
    loading.value = true
    const params = {
      page: pagination.page,
      page_size: pagination.size,
      ...searchForm
    }
    
    const response = await userStore.getUserGroups(params)
    groups.value = response.results
    pagination.total = response.count
  } catch (error) {
    ElMessage.error('加载分组列表失败')
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  pagination.page = 1
  loadGroups()
}

const handleReset = () => {
  Object.assign(searchForm, {
    name: '',
    level: '',
    status: ''
  })
  handleSearch()
}

const handleSizeChange = (size: number) => {
  pagination.size = size
  loadGroups()
}

const handlePageChange = (page: number) => {
  pagination.page = page
  loadGroups()
}

const handleEdit = (group: any) => {
  editingGroup.value = group
  Object.assign(formData, group)
  showCreateDialog.value = true
}

const handleViewMembers = async (group: any) => {
  try {
    const response = await userStore.getGroupMembers(group.id)
    members.value = response.results
    showMembersDialog.value = true
  } catch (error) {
    ElMessage.error('加载成员列表失败')
  }
}

const handleToggleStatus = async (group: any) => {
  try {
    const newStatus = group.status === 'active' ? 'inactive' : 'active'
    await userStore.updateUserGroup(group.id, { status: newStatus })
    ElMessage.success('状态更新成功')
    loadGroups()
  } catch (error) {
    ElMessage.error('状态更新失败')
  }
}

const handleDelete = async (group: any) => {
  try {
    await ElMessageBox.confirm('确定要删除这个分组吗？', '确认删除', {
      type: 'warning'
    })
    
    await userStore.deleteUserGroup(group.id)
    ElMessage.success('删除成功')
    loadGroups()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

const handleSubmit = async () => {
  try {
    await formRef.value.validate()
    
    if (editingGroup.value) {
      await userStore.updateUserGroup(editingGroup.value.id, formData)
      ElMessage.success('更新成功')
    } else {
      await userStore.createUserGroup(formData)
      ElMessage.success('创建成功')
    }
    
    showCreateDialog.value = false
    loadGroups()
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

const handleDialogClose = () => {
  editingGroup.value = null
  Object.assign(formData, {
    name: '',
    level: '',
    description: '',
    min_points: 0,
    max_points: null,
    upgrade_points: 1000,
    discount_rate: 0,
    bonus_rate: 0,
    withdraw_limit: 10000,
    daily_bet_limit: 50000,
    free_withdraw_count: 0,
    priority_support: false,
    exclusive_games: false,
    status: 'active'
  })
}

// 生命周期
onMounted(() => {
  loadGroups()
})
</script>

<style scoped>
.user-groups-view {
  padding: 20px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.search-section {
  background: #fff;
  padding: 20px;
  border-radius: 4px;
  margin-bottom: 20px;
}

.table-section {
  background: #fff;
  padding: 20px;
  border-radius: 4px;
}

.pagination-section {
  margin-top: 20px;
  text-align: right;
}
</style>
