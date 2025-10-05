<template>
  <div class="sms-management">
    <el-card class="page-header">
      <template #header>
        <div class="card-header">
          <span>短信管理</span>
          <el-button type="primary" @click="refreshData">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
      </template>
    </el-card>

    <!-- 短信配置管理 -->
    <el-card class="management-card">
      <template #header>
        <div class="card-header">
          <span>短信配置管理</span>
          <el-button type="primary" @click="showSMSConfigDialog = true">
            <el-icon><Plus /></el-icon>
            添加配置
          </el-button>
        </div>
      </template>
      
      <el-table :data="smsConfigs" v-loading="loading">
        <el-table-column prop="provider_name" label="提供商" />
        <el-table-column prop="provider_type" label="类型" />
        <el-table-column prop="status" label="状态">
          <template #default="{ row }">
            <el-tag :type="row.status === 'active' ? 'success' : 'danger'">
              {{ row.status === 'active' ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="api_url" label="API地址" show-overflow-tooltip />
        <el-table-column prop="daily_limit" label="日发送限制" />
        <el-table-column prop="created_at" label="创建时间" />
        <el-table-column label="操作" width="200">
          <template #default="{ row }">
            <el-button size="small" @click="editSMSConfig(row)">编辑</el-button>
            <el-button size="small" type="success" @click="testSMSConfig(row)">测试</el-button>
            <el-button size="small" type="danger" @click="deleteSMSConfig(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 短信模板管理 -->
    <el-card class="management-card">
      <template #header>
        <div class="card-header">
          <span>短信模板管理</span>
          <el-button type="primary" @click="showTemplateDialog = true">
            <el-icon><Plus /></el-icon>
            添加模板
          </el-button>
        </div>
      </template>
      
      <el-table :data="smsTemplates" v-loading="loading">
        <el-table-column prop="template_name" label="模板名称" />
        <el-table-column prop="template_type" label="模板类型" />
        <el-table-column prop="status" label="状态">
          <template #default="{ row }">
            <el-tag :type="row.status === 'active' ? 'success' : 'danger'">
              {{ row.status === 'active' ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="content" label="模板内容" show-overflow-tooltip />
        <el-table-column prop="variables" label="变量" />
        <el-table-column prop="created_at" label="创建时间" />
        <el-table-column label="操作" width="200">
          <template #default="{ row }">
            <el-button size="small" @click="editTemplate(row)">编辑</el-button>
            <el-button size="small" type="info" @click="previewTemplate(row)">预览</el-button>
            <el-button size="small" type="danger" @click="deleteTemplate(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 短信发送记录 -->
    <el-card class="management-card">
      <template #header>
        <div class="card-header">
          <span>短信发送记录</span>
          <el-button type="primary" @click="showSendDialog = true">
            <el-icon><Message /></el-icon>
            发送短信
          </el-button>
        </div>
      </template>
      
      <el-table :data="smsRecords" v-loading="loading">
        <el-table-column prop="phone_number" label="手机号" />
        <el-table-column prop="template_name" label="模板" />
        <el-table-column prop="content" label="内容" show-overflow-tooltip />
        <el-table-column prop="status" label="状态">
          <template #default="{ row }">
            <el-tag :type="getSMSStatusType(row.status)">
              {{ getSMSStatusName(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="provider_name" label="提供商" />
        <el-table-column prop="cost" label="费用" />
        <el-table-column prop="sent_at" label="发送时间" />
        <el-table-column label="操作" width="120">
          <template #default="{ row }">
            <el-button size="small" @click="viewRecord(row)">查看</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 短信黑名单管理 -->
    <el-card class="management-card">
      <template #header>
        <div class="card-header">
          <span>短信黑名单管理</span>
          <el-button type="primary" @click="showBlacklistDialog = true">
            <el-icon><Plus /></el-icon>
            添加黑名单
          </el-button>
        </div>
      </template>
      
      <el-table :data="smsBlacklist" v-loading="loading">
        <el-table-column prop="phone_number" label="手机号" />
        <el-table-column prop="reason" label="原因" />
        <el-table-column prop="status" label="状态">
          <template #default="{ row }">
            <el-tag :type="row.status === 'active' ? 'danger' : 'info'">
              {{ row.status === 'active' ? '已屏蔽' : '已解除' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" />
        <el-table-column label="操作" width="200">
          <template #default="{ row }">
            <el-button size="small" @click="editBlacklist(row)">编辑</el-button>
            <el-button size="small" type="success" @click="removeBlacklist(row)">移除</el-button>
            <el-button size="small" type="danger" @click="deleteBlacklist(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 短信配置对话框 -->
    <el-dialog v-model="showSMSConfigDialog" title="短信配置" width="600px">
      <el-form :model="smsConfigForm" label-width="100px">
        <el-form-item label="提供商名称">
          <el-input v-model="smsConfigForm.provider_name" />
        </el-form-item>
        <el-form-item label="提供商类型">
          <el-select v-model="smsConfigForm.provider_type">
            <el-option label="阿里云" value="aliyun" />
            <el-option label="腾讯云" value="tencent" />
            <el-option label="华为云" value="huawei" />
          </el-select>
        </el-form-item>
        <el-form-item label="API地址">
          <el-input v-model="smsConfigForm.api_url" />
        </el-form-item>
        <el-form-item label="API密钥">
          <el-input v-model="smsConfigForm.api_key" type="password" />
        </el-form-item>
        <el-form-item label="API密钥ID">
          <el-input v-model="smsConfigForm.api_secret" type="password" />
        </el-form-item>
        <el-form-item label="日发送限制">
          <el-input-number v-model="smsConfigForm.daily_limit" />
        </el-form-item>
        <el-form-item label="状态">
          <el-radio-group v-model="smsConfigForm.status">
            <el-radio label="active">启用</el-radio>
            <el-radio label="inactive">禁用</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showSMSConfigDialog = false">取消</el-button>
        <el-button type="primary" @click="saveSMSConfig">保存</el-button>
      </template>
    </el-dialog>

    <!-- 发送短信对话框 -->
    <el-dialog v-model="showSendDialog" title="发送短信" width="600px">
      <el-form :model="sendForm" label-width="100px">
        <el-form-item label="手机号">
          <el-input v-model="sendForm.phone_number" placeholder="请输入手机号" />
        </el-form-item>
        <el-form-item label="模板">
          <el-select v-model="sendForm.template_id" placeholder="请选择模板">
            <el-option 
              v-for="template in smsTemplates" 
              :key="template.id" 
              :label="template.template_name" 
              :value="template.id" 
            />
          </el-select>
        </el-form-item>
        <el-form-item label="变量">
          <el-input 
            v-model="sendForm.variables" 
            type="textarea" 
            placeholder="请输入变量，格式：key1=value1,key2=value2"
          />
        </el-form-item>
        <el-form-item label="内容">
          <el-input 
            v-model="sendForm.content" 
            type="textarea" 
            placeholder="短信内容"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showSendDialog = false">取消</el-button>
        <el-button type="primary" @click="sendSMS">发送</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh, Plus, Message } from '@element-plus/icons-vue'
import api from '@/utils/api'

// 响应式数据
const loading = ref(false)
const smsConfigs = ref([])
const smsTemplates = ref([])
const smsRecords = ref([])
const smsBlacklist = ref([])

// 对话框状态
const showSMSConfigDialog = ref(false)
const showTemplateDialog = ref(false)
const showSendDialog = ref(false)
const showBlacklistDialog = ref(false)

// 表单数据
const smsConfigForm = ref({
  provider_name: '',
  provider_type: '',
  api_url: '',
  api_key: '',
  api_secret: '',
  daily_limit: 1000,
  status: 'active'
})

const sendForm = ref({
  phone_number: '',
  template_id: '',
  variables: '',
  content: ''
})

// 方法
const loadData = async () => {
  loading.value = true
  try {
    // 加载短信配置
    const configResponse = await api.get('/api/sms/configs/')
    smsConfigs.value = configResponse.data.data.results || []

    // 加载短信模板
    const templateResponse = await api.get('/api/sms/templates/')
    smsTemplates.value = templateResponse.data.data.results || []

    // 加载发送记录
    const recordResponse = await api.get('/api/sms/records/')
    smsRecords.value = recordResponse.data.data.results || []

    // 加载黑名单
    const blacklistResponse = await api.get('/api/sms/blacklist/')
    smsBlacklist.value = blacklistResponse.data.data.results || []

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

const editSMSConfig = (row: any) => {
  smsConfigForm.value = { ...row }
  showSMSConfigDialog.value = true
}

const testSMSConfig = async (row: any) => {
  try {
    await api.post(`/api/sms/configs/${row.id}/test/`)
    ElMessage.success('测试成功')
  } catch (error) {
    ElMessage.error('测试失败')
  }
}

const deleteSMSConfig = async (row: any) => {
  try {
    await ElMessageBox.confirm('确定要删除这个短信配置吗？', '确认删除', {
      type: 'warning'
    })
    
    await api.delete(`/api/sms/configs/${row.id}/`)
    ElMessage.success('删除成功')
    loadData()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

const saveSMSConfig = async () => {
  try {
    if (smsConfigForm.value.id) {
      await api.put(`/api/sms/configs/${smsConfigForm.value.id}/`, smsConfigForm.value)
      ElMessage.success('更新成功')
    } else {
      await api.post('/api/sms/configs/', smsConfigForm.value)
      ElMessage.success('创建成功')
    }
    showSMSConfigDialog.value = false
    loadData()
  } catch (error) {
    ElMessage.error('保存失败')
  }
}

const editTemplate = (row: any) => {
  ElMessage.info('编辑模板功能待实现')
}

const previewTemplate = (row: any) => {
  ElMessage.info('预览模板功能待实现')
}

const deleteTemplate = (row: any) => {
  ElMessage.info('删除模板功能待实现')
}

const sendSMS = async () => {
  try {
    await api.post('/api/sms/send/', sendForm.value)
    ElMessage.success('短信发送成功')
    showSendDialog.value = false
    loadData()
  } catch (error) {
    ElMessage.error('发送失败')
  }
}

const viewRecord = (row: any) => {
  ElMessage.info('查看记录功能待实现')
}

const editBlacklist = (row: any) => {
  ElMessage.info('编辑黑名单功能待实现')
}

const removeBlacklist = (row: any) => {
  ElMessage.info('移除黑名单功能待实现')
}

const deleteBlacklist = (row: any) => {
  ElMessage.info('删除黑名单功能待实现')
}

const getSMSStatusType = (status: string) => {
  const typeMap: Record<string, string> = {
    'pending': 'warning',
    'sent': 'success',
    'failed': 'danger',
    'delivered': 'success',
    'undelivered': 'danger'
  }
  return typeMap[status] || 'default'
}

const getSMSStatusName = (status: string) => {
  const nameMap: Record<string, string> = {
    'pending': '待发送',
    'sent': '已发送',
    'failed': '发送失败',
    'delivered': '已送达',
    'undelivered': '未送达'
  }
  return nameMap[status] || status
}

// 生命周期
onMounted(() => {
  loadData()
})
</script>

<style scoped>
.sms-management {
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
