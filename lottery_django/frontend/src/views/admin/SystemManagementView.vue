<template>
  <div class="system-management">
    <el-card class="page-header">
      <template #header>
        <div class="card-header">
          <span>系统管理</span>
          <el-button type="primary" @click="refreshData">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
      </template>
    </el-card>

    <!-- 支付渠道管理 -->
    <el-card class="management-card">
      <template #header>
        <div class="card-header">
          <span>支付渠道管理</span>
          <el-button type="primary" @click="showPaymentChannelDialog = true">
            <el-icon><Plus /></el-icon>
            添加渠道
          </el-button>
        </div>
      </template>
      
      <el-table :data="paymentChannels" v-loading="loading">
        <el-table-column prop="name" label="渠道名称" />
        <el-table-column prop="channel_type" label="渠道类型" />
        <el-table-column prop="status" label="状态">
          <template #default="{ row }">
            <el-tag :type="row.status === 'active' ? 'success' : 'danger'">
              {{ row.status === 'active' ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="fee_rate" label="手续费率" />
        <el-table-column prop="min_amount" label="最小金额" />
        <el-table-column prop="max_amount" label="最大金额" />
        <el-table-column label="操作" width="200">
          <template #default="{ row }">
            <el-button size="small" @click="editPaymentChannel(row)">编辑</el-button>
            <el-button size="small" type="danger" @click="deletePaymentChannel(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 系统玩法管理 -->
    <el-card class="management-card">
      <template #header>
        <div class="card-header">
          <span>系统玩法管理</span>
          <el-button type="primary" @click="showGameplayDialog = true">
            <el-icon><Plus /></el-icon>
            添加玩法
          </el-button>
        </div>
      </template>
      
      <el-table :data="systemGameplays" v-loading="loading">
        <el-table-column prop="name" label="玩法名称" />
        <el-table-column prop="game_type" label="游戏类型" />
        <el-table-column prop="status" label="状态">
          <template #default="{ row }">
            <el-tag :type="row.status === 'active' ? 'success' : 'danger'">
              {{ row.status === 'active' ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="min_bet" label="最小投注" />
        <el-table-column prop="max_bet" label="最大投注" />
        <el-table-column prop="win_rate" label="中奖率" />
        <el-table-column label="操作" width="200">
          <template #default="{ row }">
            <el-button size="small" @click="editGameplay(row)">编辑</el-button>
            <el-button size="small" type="danger" @click="deleteGameplay(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 投诉反馈管理 -->
    <el-card class="management-card">
      <template #header>
        <div class="card-header">
          <span>投诉反馈管理</span>
        </div>
      </template>
      
      <el-table :data="complaintFeedbacks" v-loading="loading">
        <el-table-column prop="user_nickname" label="用户" />
        <el-table-column prop="feedback_type" label="反馈类型" />
        <el-table-column prop="status" label="状态">
          <template #default="{ row }">
            <el-tag :type="getFeedbackStatusType(row.status)">
              {{ getFeedbackStatusName(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="content" label="内容" show-overflow-tooltip />
        <el-table-column prop="created_at" label="创建时间" />
        <el-table-column label="操作" width="200">
          <template #default="{ row }">
            <el-button size="small" @click="viewFeedback(row)">查看</el-button>
            <el-button size="small" type="success" @click="handleFeedback(row)">处理</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 域名配置管理 -->
    <el-card class="management-card">
      <template #header>
        <div class="card-header">
          <span>域名配置管理</span>
          <el-button type="primary" @click="showDomainDialog = true">
            <el-icon><Plus /></el-icon>
            添加域名
          </el-button>
        </div>
      </template>
      
      <el-table :data="domainConfigs" v-loading="loading">
        <el-table-column prop="domain_name" label="域名" />
        <el-table-column prop="domain_type" label="类型" />
        <el-table-column prop="status" label="状态">
          <template #default="{ row }">
            <el-tag :type="row.status === 'active' ? 'success' : 'danger'">
              {{ row.status === 'active' ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="ssl_enabled" label="SSL">
          <template #default="{ row }">
            <el-tag :type="row.ssl_enabled ? 'success' : 'info'">
              {{ row.ssl_enabled ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" />
        <el-table-column label="操作" width="200">
          <template #default="{ row }">
            <el-button size="small" @click="editDomain(row)">编辑</el-button>
            <el-button size="small" type="danger" @click="deleteDomain(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 布局管理 -->
    <el-card class="management-card">
      <template #header>
        <div class="card-header">
          <span>布局管理</span>
          <el-button type="primary" @click="showLayoutDialog = true">
            <el-icon><Plus /></el-icon>
            添加布局
          </el-button>
        </div>
      </template>
      
      <el-table :data="layoutManagements" v-loading="loading">
        <el-table-column prop="layout_name" label="布局名称" />
        <el-table-column prop="layout_type" label="布局类型" />
        <el-table-column prop="status" label="状态">
          <template #default="{ row }">
            <el-tag :type="row.status === 'active' ? 'success' : 'danger'">
              {{ row.status === 'active' ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="config" label="配置" show-overflow-tooltip />
        <el-table-column prop="created_at" label="创建时间" />
        <el-table-column label="操作" width="200">
          <template #default="{ row }">
            <el-button size="small" @click="editLayout(row)">编辑</el-button>
            <el-button size="small" type="danger" @click="deleteLayout(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 支付渠道对话框 -->
    <el-dialog v-model="showPaymentChannelDialog" title="支付渠道" width="600px">
      <el-form :model="paymentChannelForm" label-width="100px">
        <el-form-item label="渠道名称">
          <el-input v-model="paymentChannelForm.name" />
        </el-form-item>
        <el-form-item label="渠道类型">
          <el-select v-model="paymentChannelForm.channel_type">
            <el-option label="支付宝" value="alipay" />
            <el-option label="微信支付" value="wechat" />
            <el-option label="银行卡" value="bank" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-radio-group v-model="paymentChannelForm.status">
            <el-radio label="active">启用</el-radio>
            <el-radio label="inactive">禁用</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="手续费率">
          <el-input-number v-model="paymentChannelForm.fee_rate" :precision="2" />
        </el-form-item>
        <el-form-item label="最小金额">
          <el-input-number v-model="paymentChannelForm.min_amount" />
        </el-form-item>
        <el-form-item label="最大金额">
          <el-input-number v-model="paymentChannelForm.max_amount" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showPaymentChannelDialog = false">取消</el-button>
        <el-button type="primary" @click="savePaymentChannel">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh, Plus } from '@element-plus/icons-vue'
import api from '@/utils/api'

// 响应式数据
const loading = ref(false)
const paymentChannels = ref([])
const systemGameplays = ref([])
const complaintFeedbacks = ref([])
const domainConfigs = ref([])
const layoutManagements = ref([])

// 对话框状态
const showPaymentChannelDialog = ref(false)
const showGameplayDialog = ref(false)
const showDomainDialog = ref(false)
const showLayoutDialog = ref(false)

// 表单数据
const paymentChannelForm = ref({
  name: '',
  channel_type: '',
  status: 'active',
  fee_rate: 0,
  min_amount: 0,
  max_amount: 0
})

// 方法
const loadData = async () => {
  loading.value = true
  try {
    // 加载支付渠道
    const paymentResponse = await api.get('/api/system/payment-channels/')
    paymentChannels.value = paymentResponse.data.data.results || []

    // 加载系统玩法
    const gameplayResponse = await api.get('/api/system/system-gameplays/')
    systemGameplays.value = gameplayResponse.data.data.results || []

    // 加载投诉反馈
    const feedbackResponse = await api.get('/api/system/complaint-feedbacks/')
    complaintFeedbacks.value = feedbackResponse.data.data.results || []

    // 加载域名配置
    const domainResponse = await api.get('/api/system/domain-configs/')
    domainConfigs.value = domainResponse.data.data.results || []

    // 加载布局管理
    const layoutResponse = await api.get('/api/system/layout-managements/')
    layoutManagements.value = layoutResponse.data.data.results || []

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

const editPaymentChannel = (row: any) => {
  paymentChannelForm.value = { ...row }
  showPaymentChannelDialog.value = true
}

const deletePaymentChannel = async (row: any) => {
  try {
    await ElMessageBox.confirm('确定要删除这个支付渠道吗？', '确认删除', {
      type: 'warning'
    })
    
    await api.delete(`/api/system/payment-channels/${row.id}/`)
    ElMessage.success('删除成功')
    loadData()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

const savePaymentChannel = async () => {
  try {
    if (paymentChannelForm.value.id) {
      await api.put(`/api/system/payment-channels/${paymentChannelForm.value.id}/`, paymentChannelForm.value)
      ElMessage.success('更新成功')
    } else {
      await api.post('/api/system/payment-channels/', paymentChannelForm.value)
      ElMessage.success('创建成功')
    }
    showPaymentChannelDialog.value = false
    loadData()
  } catch (error) {
    ElMessage.error('保存失败')
  }
}

const getFeedbackStatusType = (status: string) => {
  const typeMap: Record<string, string> = {
    'pending': 'warning',
    'processing': 'info',
    'resolved': 'success',
    'rejected': 'danger'
  }
  return typeMap[status] || 'default'
}

const getFeedbackStatusName = (status: string) => {
  const nameMap: Record<string, string> = {
    'pending': '待处理',
    'processing': '处理中',
    'resolved': '已解决',
    'rejected': '已拒绝'
  }
  return nameMap[status] || status
}

const viewFeedback = (row: any) => {
  ElMessage.info('查看反馈详情功能待实现')
}

const handleFeedback = (row: any) => {
  ElMessage.info('处理反馈功能待实现')
}

const editGameplay = (row: any) => {
  ElMessage.info('编辑玩法功能待实现')
}

const deleteGameplay = (row: any) => {
  ElMessage.info('删除玩法功能待实现')
}

const editDomain = (row: any) => {
  ElMessage.info('编辑域名功能待实现')
}

const deleteDomain = (row: any) => {
  ElMessage.info('删除域名功能待实现')
}

const editLayout = (row: any) => {
  ElMessage.info('编辑布局功能待实现')
}

const deleteLayout = (row: any) => {
  ElMessage.info('删除布局功能待实现')
}

// 生命周期
onMounted(() => {
  loadData()
})
</script>

<style scoped>
.system-management {
  padding: 0;
}

.page-header {
  margin-bottom: 20px;
}

.management-card {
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
</style>
