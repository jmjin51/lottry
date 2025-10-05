<template>
  <div class="configs-view">
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-left">
        <h2>系统设置</h2>
        <p>管理系统配置参数</p>
      </div>
      <div class="header-right">
        <el-button type="primary" @click="saveAllConfigs">
          <el-icon><Check /></el-icon>
          保存所有
        </el-button>
        <el-button @click="refreshData">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
        <el-button type="warning" @click="resetToDefault">
          <el-icon><RefreshLeft /></el-icon>
          重置默认
        </el-button>
      </div>
    </div>

    <!-- 配置分类标签页 -->
    <div class="config-tabs">
      <el-tabs v-model="activeTab" type="card">
        <!-- 基础设置 -->
        <el-tab-pane label="基础设置" name="basic">
          <el-card>
            <template #header>
              <div class="card-header">
                <span>基础配置</span>
                <el-button size="small" type="primary" @click="saveConfigGroup('basic')">
                  保存此组
                </el-button>
              </div>
            </template>
            
            <el-form :model="configs.basic" label-width="150px">
              <el-form-item label="网站名称">
                <el-input v-model="configs.basic.site_name" placeholder="请输入网站名称" />
              </el-form-item>
              <el-form-item label="网站描述">
                <el-input
                  v-model="configs.basic.site_description"
                  type="textarea"
                  :rows="3"
                  placeholder="请输入网站描述"
                />
              </el-form-item>
              <el-form-item label="网站关键词">
                <el-input v-model="configs.basic.site_keywords" placeholder="请输入关键词，用逗号分隔" />
              </el-form-item>
              <el-form-item label="网站Logo">
                <el-input v-model="configs.basic.site_logo" placeholder="请输入Logo URL" />
              </el-form-item>
              <el-form-item label="网站图标">
                <el-input v-model="configs.basic.site_favicon" placeholder="请输入网站图标URL" />
              </el-form-item>
              <el-form-item label="默认语言">
                <el-select v-model="configs.basic.default_language" placeholder="选择默认语言">
                  <el-option label="中文" value="zh-cn" />
                  <el-option label="英文" value="en" />
                  <el-option label="繁体中文" value="zh-tw" />
                </el-select>
              </el-form-item>
              <el-form-item label="时区设置">
                <el-select v-model="configs.basic.timezone" placeholder="选择时区">
                  <el-option label="北京时间 (UTC+8)" value="Asia/Shanghai" />
                  <el-option label="东京时间 (UTC+9)" value="Asia/Tokyo" />
                  <el-option label="纽约时间 (UTC-5)" value="America/New_York" />
                  <el-option label="伦敦时间 (UTC+0)" value="Europe/London" />
                </el-select>
              </el-form-item>
            </el-form>
          </el-card>
        </el-tab-pane>

        <!-- 用户设置 -->
        <el-tab-pane label="用户设置" name="user">
          <el-card>
            <template #header>
              <div class="card-header">
                <span>用户配置</span>
                <el-button size="small" type="primary" @click="saveConfigGroup('user')">
                  保存此组
                </el-button>
              </div>
            </template>
            
            <el-form :model="configs.user" label-width="150px">
              <el-form-item label="允许用户注册">
                <el-switch v-model="configs.user.allow_registration" />
              </el-form-item>
              <el-form-item label="需要邮箱验证">
                <el-switch v-model="configs.user.require_email_verification" />
              </el-form-item>
              <el-form-item label="需要手机验证">
                <el-switch v-model="configs.user.require_phone_verification" />
              </el-form-item>
              <el-form-item label="默认用户组">
                <el-select v-model="configs.user.default_user_group" placeholder="选择默认用户组">
                  <el-option label="普通用户" value="normal" />
                  <el-option label="VIP用户" value="vip" />
                  <el-option label="高级用户" value="premium" />
                </el-select>
              </el-form-item>
              <el-form-item label="用户注册奖励">
                <el-input-number
                  v-model="configs.user.registration_bonus"
                  :min="0"
                  :max="10000"
                  placeholder="注册奖励金额"
                />
              </el-form-item>
              <el-form-item label="每日签到奖励">
                <el-input-number
                  v-model="configs.user.daily_checkin_bonus"
                  :min="0"
                  :max="1000"
                  placeholder="每日签到奖励"
                />
              </el-form-item>
              <el-form-item label="最大登录失败次数">
                <el-input-number
                  v-model="configs.user.max_login_attempts"
                  :min="3"
                  :max="20"
                  placeholder="最大登录失败次数"
                />
              </el-form-item>
              <el-form-item label="账户锁定时间(分钟)">
                <el-input-number
                  v-model="configs.user.account_lockout_duration"
                  :min="5"
                  :max="1440"
                  placeholder="账户锁定时间"
                />
              </el-form-item>
            </el-form>
          </el-card>
        </el-tab-pane>

        <!-- 投注设置 -->
        <el-tab-pane label="投注设置" name="betting">
          <el-card>
            <template #header>
              <div class="card-header">
                <span>投注配置</span>
                <el-button size="small" type="primary" @click="saveConfigGroup('betting')">
                  保存此组
                </el-button>
              </div>
            </template>
            
            <el-form :model="configs.betting" label-width="150px">
              <el-form-item label="最小投注金额">
                <el-input-number
                  v-model="configs.betting.min_bet_amount"
                  :min="1"
                  :max="1000"
                  placeholder="最小投注金额"
                />
              </el-form-item>
              <el-form-item label="最大投注金额">
                <el-input-number
                  v-model="configs.betting.max_bet_amount"
                  :min="100"
                  :max="100000"
                  placeholder="最大投注金额"
                />
              </el-form-item>
              <el-form-item label="单注最大金额">
                <el-input-number
                  v-model="configs.betting.max_single_bet"
                  :min="10"
                  :max="50000"
                  placeholder="单注最大金额"
                />
              </el-form-item>
              <el-form-item label="每日投注限额">
                <el-input-number
                  v-model="configs.betting.daily_bet_limit"
                  :min="100"
                  :max="1000000"
                  placeholder="每日投注限额"
                />
              </el-form-item>
              <el-form-item label="投注手续费率(%)">
                <el-input-number
                  v-model="configs.betting.betting_fee_rate"
                  :min="0"
                  :max="10"
                  :precision="2"
                  placeholder="投注手续费率"
                />
              </el-form-item>
              <el-form-item label="自动结算">
                <el-switch v-model="configs.betting.auto_settlement" />
              </el-form-item>
              <el-form-item label="结算延迟时间(秒)">
                <el-input-number
                  v-model="configs.betting.settlement_delay"
                  :min="0"
                  :max="3600"
                  placeholder="结算延迟时间"
                />
              </el-form-item>
              <el-form-item label="允许取消投注">
                <el-switch v-model="configs.betting.allow_cancel_bet" />
              </el-form-item>
              <el-form-item label="取消投注时限(分钟)">
                <el-input-number
                  v-model="configs.betting.cancel_bet_timeout"
                  :min="1"
                  :max="60"
                  placeholder="取消投注时限"
                />
              </el-form-item>
            </el-form>
          </el-card>
        </el-tab-pane>

        <!-- 支付设置 -->
        <el-tab-pane label="支付设置" name="payment">
          <el-card>
            <template #header>
              <div class="card-header">
                <span>支付配置</span>
                <el-button size="small" type="primary" @click="saveConfigGroup('payment')">
                  保存此组
                </el-button>
              </div>
            </template>
            
            <el-form :model="configs.payment" label-width="150px">
              <el-form-item label="最小充值金额">
                <el-input-number
                  v-model="configs.payment.min_deposit_amount"
                  :min="1"
                  :max="1000"
                  placeholder="最小充值金额"
                />
              </el-form-item>
              <el-form-item label="最大充值金额">
                <el-input-number
                  v-model="configs.payment.max_deposit_amount"
                  :min="100"
                  :max="100000"
                  placeholder="最大充值金额"
                />
              </el-form-item>
              <el-form-item label="最小提现金额">
                <el-input-number
                  v-model="configs.payment.min_withdraw_amount"
                  :min="10"
                  :max="1000"
                  placeholder="最小提现金额"
                />
              </el-form-item>
              <el-form-item label="最大提现金额">
                <el-input-number
                  v-model="configs.payment.max_withdraw_amount"
                  :min="100"
                  :max="100000"
                  placeholder="最大提现金额"
                />
              </el-form-item>
              <el-form-item label="提现手续费率(%)">
                <el-input-number
                  v-model="configs.payment.withdraw_fee_rate"
                  :min="0"
                  :max="5"
                  :precision="2"
                  placeholder="提现手续费率"
                />
              </el-form-item>
              <el-form-item label="提现审核">
                <el-switch v-model="configs.payment.withdraw_approval_required" />
              </el-form-item>
              <el-form-item label="支付宝支付">
                <el-switch v-model="configs.payment.alipay_enabled" />
              </el-form-item>
              <el-form-item label="微信支付">
                <el-switch v-model="configs.payment.wechat_pay_enabled" />
              </el-form-item>
              <el-form-item label="银行卡支付">
                <el-switch v-model="configs.payment.bank_card_enabled" />
              </el-form-item>
            </el-form>
          </el-card>
        </el-tab-pane>

        <!-- 安全设置 -->
        <el-tab-pane label="安全设置" name="security">
          <el-card>
            <template #header>
              <div class="card-header">
                <span>安全配置</span>
                <el-button size="small" type="primary" @click="saveConfigGroup('security')">
                  保存此组
                </el-button>
              </div>
            </template>
            
            <el-form :model="configs.security" label-width="150px">
              <el-form-item label="启用HTTPS">
                <el-switch v-model="configs.security.enable_https" />
              </el-form-item>
              <el-form-item label="强制HTTPS">
                <el-switch v-model="configs.security.force_https" />
              </el-form-item>
              <el-form-item label="启用CSRF保护">
                <el-switch v-model="configs.security.enable_csrf_protection" />
              </el-form-item>
              <el-form-item label="启用XSS保护">
                <el-switch v-model="configs.security.enable_xss_protection" />
              </el-form-item>
              <el-form-item label="启用SQL注入保护">
                <el-switch v-model="configs.security.enable_sql_injection_protection" />
              </el-form-item>
              <el-form-item label="会话超时时间(分钟)">
                <el-input-number
                  v-model="configs.security.session_timeout"
                  :min="5"
                  :max="1440"
                  placeholder="会话超时时间"
                />
              </el-form-item>
              <el-form-item label="密码最小长度">
                <el-input-number
                  v-model="configs.security.min_password_length"
                  :min="6"
                  :max="20"
                  placeholder="密码最小长度"
                />
              </el-form-item>
              <el-form-item label="密码复杂度要求">
                <el-checkbox-group v-model="configs.security.password_requirements">
                  <el-checkbox label="uppercase">包含大写字母</el-checkbox>
                  <el-checkbox label="lowercase">包含小写字母</el-checkbox>
                  <el-checkbox label="numbers">包含数字</el-checkbox>
                  <el-checkbox label="symbols">包含特殊字符</el-checkbox>
                </el-checkbox-group>
              </el-form-item>
              <el-form-item label="IP白名单">
                <el-input
                  v-model="configs.security.ip_whitelist"
                  type="textarea"
                  :rows="3"
                  placeholder="输入IP地址，每行一个"
                />
              </el-form-item>
              <el-form-item label="IP黑名单">
                <el-input
                  v-model="configs.security.ip_blacklist"
                  type="textarea"
                  :rows="3"
                  placeholder="输入IP地址，每行一个"
                />
              </el-form-item>
            </el-form>
          </el-card>
        </el-tab-pane>

        <!-- 系统设置 -->
        <el-tab-pane label="系统设置" name="system">
          <el-card>
            <template #header>
              <div class="card-header">
                <span>系统配置</span>
                <el-button size="small" type="primary" @click="saveConfigGroup('system')">
                  保存此组
                </el-button>
              </div>
            </template>
            
            <el-form :model="configs.system" label-width="150px">
              <el-form-item label="调试模式">
                <el-switch v-model="configs.system.debug_mode" />
              </el-form-item>
              <el-form-item label="维护模式">
                <el-switch v-model="configs.system.maintenance_mode" />
              </el-form-item>
              <el-form-item label="维护提示信息">
                <el-input
                  v-model="configs.system.maintenance_message"
                  type="textarea"
                  :rows="3"
                  placeholder="维护模式提示信息"
                />
              </el-form-item>
              <el-form-item label="日志级别">
                <el-select v-model="configs.system.log_level" placeholder="选择日志级别">
                  <el-option label="DEBUG" value="DEBUG" />
                  <el-option label="INFO" value="INFO" />
                  <el-option label="WARNING" value="WARNING" />
                  <el-option label="ERROR" value="ERROR" />
                  <el-option label="CRITICAL" value="CRITICAL" />
                </el-select>
              </el-form-item>
              <el-form-item label="日志保留天数">
                <el-input-number
                  v-model="configs.system.log_retention_days"
                  :min="1"
                  :max="365"
                  placeholder="日志保留天数"
                />
              </el-form-item>
              <el-form-item label="数据库连接池大小">
                <el-input-number
                  v-model="configs.system.db_pool_size"
                  :min="5"
                  :max="100"
                  placeholder="数据库连接池大小"
                />
              </el-form-item>
              <el-form-item label="Redis连接池大小">
                <el-input-number
                  v-model="configs.system.redis_pool_size"
                  :min="5"
                  :max="100"
                  placeholder="Redis连接池大小"
                />
              </el-form-item>
              <el-form-item label="任务队列大小">
                <el-input-number
                  v-model="configs.system.task_queue_size"
                  :min="100"
                  :max="10000"
                  placeholder="任务队列大小"
                />
              </el-form-item>
              <el-form-item label="文件上传大小限制(MB)">
                <el-input-number
                  v-model="configs.system.max_upload_size"
                  :min="1"
                  :max="1000"
                  placeholder="文件上传大小限制"
                />
              </el-form-item>
            </el-form>
          </el-card>
        </el-tab-pane>
      </el-tabs>
    </div>

    <!-- 配置历史对话框 -->
    <el-dialog
      v-model="historyDialogVisible"
      title="配置历史"
      width="800px"
      :close-on-click-modal="false"
    >
      <el-table :data="configHistory" stripe>
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="config_key" label="配置键" width="150" />
        <el-table-column prop="old_value" label="原值" min-width="150" show-overflow-tooltip />
        <el-table-column prop="new_value" label="新值" min-width="150" show-overflow-tooltip />
        <el-table-column prop="updated_by.username" label="操作者" width="120" />
        <el-table-column prop="updated_at" label="更新时间" width="180">
          <template #default="{ row }">
            {{ formatDateTime(row.updated_at) }}
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useAdminStore } from '@/stores/admin'
import { formatDateTime } from '@/utils/format'

const adminStore = useAdminStore()

// 响应式数据
const activeTab = ref('basic')
const historyDialogVisible = ref(false)
const configHistory = ref([])

// 配置数据
const configs = reactive({
  basic: {
    site_name: '',
    site_description: '',
    site_keywords: '',
    site_logo: '',
    site_favicon: '',
    default_language: 'zh-cn',
    timezone: 'Asia/Shanghai'
  },
  user: {
    allow_registration: true,
    require_email_verification: false,
    require_phone_verification: false,
    default_user_group: 'normal',
    registration_bonus: 0,
    daily_checkin_bonus: 0,
    max_login_attempts: 5,
    account_lockout_duration: 30
  },
  betting: {
    min_bet_amount: 1,
    max_bet_amount: 10000,
    max_single_bet: 1000,
    daily_bet_limit: 50000,
    betting_fee_rate: 0,
    auto_settlement: true,
    settlement_delay: 0,
    allow_cancel_bet: true,
    cancel_bet_timeout: 5
  },
  payment: {
    min_deposit_amount: 10,
    max_deposit_amount: 50000,
    min_withdraw_amount: 50,
    max_withdraw_amount: 100000,
    withdraw_fee_rate: 0.5,
    withdraw_approval_required: true,
    alipay_enabled: true,
    wechat_pay_enabled: true,
    bank_card_enabled: true
  },
  security: {
    enable_https: true,
    force_https: false,
    enable_csrf_protection: true,
    enable_xss_protection: true,
    enable_sql_injection_protection: true,
    session_timeout: 30,
    min_password_length: 8,
    password_requirements: ['lowercase', 'numbers'],
    ip_whitelist: '',
    ip_blacklist: ''
  },
  system: {
    debug_mode: false,
    maintenance_mode: false,
    maintenance_message: '系统维护中，请稍后再试',
    log_level: 'INFO',
    log_retention_days: 30,
    db_pool_size: 20,
    redis_pool_size: 20,
    task_queue_size: 1000,
    max_upload_size: 10
  }
})

// 方法
const loadData = async () => {
  try {
    await adminStore.getSystemConfigs()
    // 这里应该将API返回的配置数据映射到configs对象
    // 暂时使用默认值
  } catch (error) {
    ElMessage.error('加载配置失败')
  }
}

const saveConfigGroup = async (groupName: string) => {
  try {
    const configData = configs[groupName]
    // 这里应该调用API保存配置
    ElMessage.success(`${groupName} 配置保存成功`)
  } catch (error) {
    ElMessage.error('保存配置失败')
  }
}

const saveAllConfigs = async () => {
  try {
    await ElMessageBox.confirm('确定要保存所有配置吗？', '确认保存', {
      type: 'warning'
    })
    
    // 这里应该调用API保存所有配置
    ElMessage.success('所有配置保存成功')
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('保存配置失败')
    }
  }
}

const resetToDefault = async () => {
  try {
    await ElMessageBox.confirm('确定要重置为默认配置吗？这将覆盖所有当前设置！', '确认重置', {
      type: 'warning'
    })
    
    // 这里应该调用API重置配置
    ElMessage.success('配置已重置为默认值')
    loadData()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('重置配置失败')
    }
  }
}

const refreshData = () => {
  loadData()
}

const showConfigHistory = () => {
  historyDialogVisible.value = true
  // 这里应该加载配置历史数据
}

// 生命周期
onMounted(() => {
  loadData()
})
</script>

<style scoped>
.configs-view {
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

.config-tabs {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.el-form-item {
  margin-bottom: 20px;
}

.el-checkbox-group {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.el-checkbox-group .el-checkbox {
  margin-right: 0;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .configs-view {
    padding: 10px;
  }
  
  .page-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 15px;
  }
  
  .config-tabs .el-tabs__content {
    padding: 10px 0;
  }
  
  .el-form-item {
    margin-bottom: 15px;
  }
  
  .el-checkbox-group {
    flex-direction: row;
    flex-wrap: wrap;
  }
}
</style>
