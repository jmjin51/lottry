<template>
  <div class="dashboard">
    <!-- 统计卡片 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :xs="24" :sm="12" :md="8" :lg="4" v-for="stat in statsCards" :key="stat.title">
        <el-card class="stat-card" :class="stat.type">
          <div class="stat-content">
            <div class="stat-icon">
              <el-icon :size="28">
                <component :is="stat.icon" />
              </el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stat.value }}</div>
              <div class="stat-title">{{ stat.title }}</div>
              <div class="stat-change" :class="stat.changeType">
                <el-icon>
                  <component :is="stat.changeIcon" />
                </el-icon>
                {{ stat.change }}
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
    
    <!-- 图表区域 -->
    <el-row :gutter="20" class="charts-row">
      <!-- 合买趋势图 -->
      <el-col :xs="24" :lg="12">
        <el-card class="chart-card">
          <template #header>
            <div class="card-header">
              <span>合买趋势</span>
              <el-button-group>
                <el-button 
                  v-for="period in trendPeriods" 
                  :key="period.value"
                  :type="selectedTrendPeriod === period.value ? 'primary' : 'default'"
                  size="small"
                  @click="selectedTrendPeriod = period.value"
                >
                  {{ period.label }}
                </el-button>
              </el-button-group>
            </div>
          </template>
          <div ref="trendChart" class="chart-container"></div>
        </el-card>
      </el-col>
      
      <!-- 彩票类型分布 -->
      <el-col :xs="24" :lg="12">
        <el-card class="chart-card">
          <template #header>
            <div class="card-header">
              <span>彩票类型分布</span>
            </div>
          </template>
          <div ref="distributionChart" class="chart-container"></div>
        </el-card>
      </el-col>
    </el-row>
    
    <!-- 数据表格区域 -->
    <el-row :gutter="20" class="tables-row">
      <!-- 最近活动 -->
      <el-col :xs="24" :lg="8">
        <el-card class="table-card">
          <template #header>
            <div class="card-header">
              <span>最近活动</span>
              <el-button type="text" @click="$router.push('/admin/logs')">
                查看全部
                <el-icon><ArrowRight /></el-icon>
              </el-button>
            </div>
          </template>
          <el-table :data="recentActivities" size="small">
            <el-table-column prop="admin_username" label="操作人" width="80" />
            <el-table-column prop="action" label="操作" width="60">
              <template #default="{ row }">
                <el-tag :type="getActionType(row.action)" size="small">
                  {{ getActionName(row.action) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="description" label="描述" show-overflow-tooltip />
            <el-table-column prop="created_at" label="时间" width="100">
              <template #default="{ row }">
                {{ formatTime(row.created_at) }}
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
      
      <!-- 最近合买 -->
      <el-col :xs="24" :lg="8">
        <el-card class="table-card">
          <template #header>
            <div class="card-header">
              <span>最近合买</span>
              <el-button type="text" @click="$router.push('/admin/group-buying')">
                查看全部
                <el-icon><ArrowRight /></el-icon>
              </el-button>
            </div>
          </template>
          <el-table :data="recentGroupBuyings" size="small">
            <el-table-column prop="title" label="标题" show-overflow-tooltip />
            <el-table-column prop="creator_nickname" label="发起人" width="60" />
            <el-table-column prop="total_amount" label="总金额" width="60">
              <template #default="{ row }">
                ¥{{ row.total_amount }}
              </template>
            </el-table-column>
            <el-table-column prop="status" label="状态" width="60">
              <template #default="{ row }">
                <el-tag :type="getStatusType(row.status)" size="small">
                  {{ getStatusName(row.status) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="时间" width="80">
              <template #default="{ row }">
                {{ formatTime(row.created_at) }}
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
      
      <!-- 最近投注 -->
      <el-col :xs="24" :lg="8">
        <el-card class="table-card">
          <template #header>
            <div class="card-header">
              <span>最近投注</span>
              <el-button type="text" @click="$router.push('/admin/bets')">
                查看全部
                <el-icon><ArrowRight /></el-icon>
              </el-button>
            </div>
          </template>
          <el-table :data="recentBets" size="small">
            <el-table-column prop="user_nickname" label="用户" width="60" />
            <el-table-column prop="lottery_type" label="彩票类型" width="60" />
            <el-table-column prop="amount" label="金额" width="60">
              <template #default="{ row }">
                ¥{{ row.amount }}
              </template>
            </el-table-column>
            <el-table-column prop="status" label="状态" width="60">
              <template #default="{ row }">
                <el-tag :type="getBetStatusType(row.status)" size="small">
                  {{ getBetStatusName(row.status) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="时间" width="80">
              <template #default="{ row }">
                {{ formatTime(row.created_at) }}
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>
    
    <!-- 第二行数据表格 -->
    <el-row :gutter="20" class="tables-row">
      <!-- 最近支付 -->
      <el-col :xs="24" :lg="12">
        <el-card class="table-card">
          <template #header>
            <div class="card-header">
              <span>最近支付</span>
              <el-button type="text" @click="$router.push('/admin/payments')">
                查看全部
                <el-icon><ArrowRight /></el-icon>
              </el-button>
            </div>
          </template>
          <el-table :data="recentPayments" size="small">
            <el-table-column prop="user_nickname" label="用户" width="80" />
            <el-table-column prop="amount" label="金额" width="80">
              <template #default="{ row }">
                ¥{{ row.amount }}
              </template>
            </el-table-column>
            <el-table-column prop="payment_method" label="支付方式" width="80" />
            <el-table-column prop="status" label="状态" width="80">
              <template #default="{ row }">
                <el-tag :type="getPaymentStatusType(row.status)" size="small">
                  {{ getPaymentStatusName(row.status) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="时间" width="100">
              <template #default="{ row }">
                {{ formatTime(row.created_at) }}
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
      
      <!-- 系统通知 -->
      <el-col :xs="24" :lg="12">
        <el-card class="table-card">
          <template #header>
            <div class="card-header">
              <span>系统通知</span>
              <el-button type="text" @click="$router.push('/admin/notifications')">
                查看全部
                <el-icon><ArrowRight /></el-icon>
              </el-button>
            </div>
          </template>
          <el-table :data="notifications" size="small">
            <el-table-column prop="title" label="标题" show-overflow-tooltip />
            <el-table-column prop="notification_type" label="类型" width="60">
              <template #default="{ row }">
                <el-tag :type="getNotificationType(row.notification_type)" size="small">
                  {{ getNotificationTypeName(row.notification_type) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="priority" label="优先级" width="60">
              <template #default="{ row }">
                <el-tag :type="getPriorityType(row.priority)" size="small">
                  {{ getPriorityName(row.priority) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="is_read" label="已读" width="50">
              <template #default="{ row }">
                <el-tag :type="row.is_read ? 'success' : 'warning'" size="small">
                  {{ row.is_read ? '已读' : '未读' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="时间" width="80">
              <template #default="{ row }">
                {{ formatTime(row.created_at) }}
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import {
  User, ShoppingCart, Money, TrendCharts,
  ArrowRight, ArrowUp, ArrowDown
} from '@element-plus/icons-vue'
import { useAdminStore } from '@/stores/admin'
import { formatTime } from '@/utils/date'
import * as echarts from 'echarts'

const adminStore = useAdminStore()

// 响应式数据
const statsCards = ref([
  {
    title: '总用户数',
    value: '0',
    change: '+12%',
    changeType: 'positive',
    changeIcon: 'ArrowUp',
    icon: 'User',
    type: 'primary'
  },
  {
    title: '合买总数',
    value: '0',
    change: '+8%',
    changeType: 'positive',
    changeIcon: 'ArrowUp',
    icon: 'ShoppingCart',
    type: 'success'
  },
  {
    title: '投注总数',
    value: '0',
    change: '+5%',
    changeType: 'positive',
    changeIcon: 'ArrowUp',
    icon: 'TrendCharts',
    type: 'warning'
  },
  {
    title: '支付总数',
    value: '0',
    change: '+15%',
    changeType: 'positive',
    changeIcon: 'ArrowUp',
    icon: 'Money',
    type: 'info'
  },
  {
    title: '代理商数',
    value: '0',
    change: '+3%',
    changeType: 'positive',
    changeIcon: 'ArrowUp',
    icon: 'UserFilled',
    type: 'primary'
  },
  {
    title: '店铺数',
    value: '0',
    change: '+7%',
    changeType: 'positive',
    changeIcon: 'ArrowUp',
    icon: 'Shop',
    type: 'success'
  }
])

const trendPeriods = [
  { label: '7天', value: '7d' },
  { label: '30天', value: '30d' },
  { label: '90天', value: '90d' }
]

const selectedTrendPeriod = ref('7d')
const recentActivities = ref([])
const recentGroupBuyings = ref([])
const recentBets = ref([])
const recentPayments = ref([])
const notifications = ref([])

// 图表引用
const trendChart = ref()
const distributionChart = ref()

// 方法
const loadDashboardData = async () => {
  try {
    const response = await adminStore.getDashboardData()
    const data = response.data
    
    // 更新统计卡片
    statsCards.value[0].value = data.stats.users.toString()
    statsCards.value[1].value = data.stats.group_buyings.toString()
    statsCards.value[2].value = data.stats.bets.toString()
    statsCards.value[3].value = data.stats.payments.toString()
    statsCards.value[4].value = data.stats.agents.toString()
    statsCards.value[5].value = data.stats.stores.toString()
    
    // 更新表格数据
    recentActivities.value = data.recent_activities
    recentGroupBuyings.value = data.recent_group_buyings
    recentBets.value = data.recent_bets
    recentPayments.value = data.recent_payments
    notifications.value = data.notifications
    
    // 渲染图表
    await nextTick()
    renderTrendChart(data.charts.group_buying_trend)
    renderDistributionChart(data.charts.lottery_type_distribution)
    
  } catch (error) {
    ElMessage.error('加载仪表板数据失败')
    console.error('加载仪表板数据失败:', error)
  }
}

const renderTrendChart = (data: any[]) => {
  if (!trendChart.value) return
  
  const chart = echarts.init(trendChart.value)
  const option = {
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'cross'
      }
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      data: data.map(item => item.date)
    },
    yAxis: {
      type: 'value'
    },
    series: [{
      name: '合买数量',
      type: 'line',
      smooth: true,
      data: data.map(item => item.count),
      itemStyle: {
        color: '#1890ff'
      },
      areaStyle: {
        color: {
          type: 'linear',
          x: 0,
          y: 0,
          x2: 0,
          y2: 1,
          colorStops: [{
            offset: 0, color: 'rgba(24, 144, 255, 0.3)'
          }, {
            offset: 1, color: 'rgba(24, 144, 255, 0.1)'
          }]
        }
      }
    }]
  }
  
  chart.setOption(option)
  
  // 响应式调整
  window.addEventListener('resize', () => {
    chart.resize()
  })
}

const renderDistributionChart = (data: any[]) => {
  if (!distributionChart.value) return
  
  const chart = echarts.init(distributionChart.value)
  const option = {
    tooltip: {
      trigger: 'item',
      formatter: '{a} <br/>{b}: {c} ({d}%)'
    },
    legend: {
      orient: 'vertical',
      left: 'left',
      top: 'center'
    },
    series: [{
      name: '彩票类型',
      type: 'pie',
      radius: ['40%', '70%'],
      center: ['60%', '50%'],
      data: data,
      emphasis: {
        itemStyle: {
          shadowBlur: 10,
          shadowOffsetX: 0,
          shadowColor: 'rgba(0, 0, 0, 0.5)'
        }
      }
    }]
  }
  
  chart.setOption(option)
  
  // 响应式调整
  window.addEventListener('resize', () => {
    chart.resize()
  })
}

const getActionType = (action: string) => {
  const typeMap: Record<string, string> = {
    'create': 'success',
    'update': 'warning',
    'delete': 'danger',
    'login': 'info',
    'logout': 'info'
  }
  return typeMap[action] || 'default'
}

const getActionName = (action: string) => {
  const nameMap: Record<string, string> = {
    'create': '创建',
    'update': '更新',
    'delete': '删除',
    'login': '登录',
    'logout': '登出',
    'view': '查看',
    'export': '导出',
    'import': '导入',
    'approve': '审批',
    'reject': '拒绝'
  }
  return nameMap[action] || action
}

const getStatusType = (status: string) => {
  const typeMap: Record<string, string> = {
    'recruiting': 'warning',
    'recruited': 'success',
    'completed': 'info',
    'cancelled': 'danger'
  }
  return typeMap[status] || 'default'
}

const getStatusName = (status: string) => {
  const nameMap: Record<string, string> = {
    'recruiting': '招募中',
    'recruited': '已满员',
    'completed': '已完成',
    'cancelled': '已取消'
  }
  return nameMap[status] || status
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

const getPaymentStatusType = (status: string) => {
  const typeMap: Record<string, string> = {
    'pending': 'warning',
    'processing': 'info',
    'completed': 'success',
    'failed': 'danger',
    'cancelled': 'info'
  }
  return typeMap[status] || 'default'
}

const getPaymentStatusName = (status: string) => {
  const nameMap: Record<string, string> = {
    'pending': '待支付',
    'processing': '处理中',
    'completed': '已完成',
    'failed': '失败',
    'cancelled': '已取消'
  }
  return nameMap[status] || status
}

const getNotificationType = (type: string) => {
  const typeMap: Record<string, string> = {
    'system': 'info',
    'warning': 'warning',
    'error': 'danger',
    'success': 'success'
  }
  return typeMap[type] || 'default'
}

const getNotificationTypeName = (type: string) => {
  const nameMap: Record<string, string> = {
    'system': '系统',
    'warning': '警告',
    'error': '错误',
    'success': '成功'
  }
  return nameMap[type] || type
}

const getPriorityType = (priority: string) => {
  const typeMap: Record<string, string> = {
    'low': 'info',
    'normal': 'default',
    'high': 'warning',
    'urgent': 'danger'
  }
  return typeMap[priority] || 'default'
}

const getPriorityName = (priority: string) => {
  const nameMap: Record<string, string> = {
    'low': '低',
    'normal': '普通',
    'high': '高',
    'urgent': '紧急'
  }
  return nameMap[priority] || priority
}

// 生命周期
onMounted(() => {
  loadDashboardData()
})
</script>

<style scoped>
.dashboard {
  padding: 0;
}

.stats-row {
  margin-bottom: 20px;
}

.stat-card {
  height: 120px;
  transition: transform 0.3s, box-shadow 0.3s;
}

.stat-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

.stat-content {
  display: flex;
  align-items: center;
  height: 100%;
}

.stat-icon {
  margin-right: 16px;
  opacity: 0.8;
}

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 24px;
  font-weight: bold;
  color: #333;
  margin-bottom: 4px;
}

.stat-title {
  font-size: 14px;
  color: #666;
  margin-bottom: 4px;
}

.stat-change {
  font-size: 12px;
  display: flex;
  align-items: center;
  gap: 4px;
}

.stat-change.positive {
  color: #52c41a;
}

.stat-change.negative {
  color: #ff4d4f;
}

.charts-row {
  margin-bottom: 20px;
}

.chart-card {
  height: 400px;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.chart-container {
  height: 320px;
  width: 100%;
}

.tables-row {
  margin-bottom: 20px;
}

.table-card {
  height: 400px;
}

/* 统计卡片类型样式 */
.stat-card.primary .stat-icon {
  color: #1890ff;
}

.stat-card.success .stat-icon {
  color: #52c41a;
}

.stat-card.warning .stat-icon {
  color: #faad14;
}

.stat-card.info .stat-icon {
  color: #13c2c2;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .stats-row .el-col {
    margin-bottom: 16px;
  }
  
  .charts-row .el-col {
    margin-bottom: 16px;
  }
  
  .tables-row .el-col {
    margin-bottom: 16px;
  }
  
  .chart-container {
    height: 250px;
  }
  
  .table-card {
    height: 300px;
  }
}
</style>
