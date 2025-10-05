<template>
  <div class="mobile-home">
    <!-- 用户信息卡片 -->
    <div class="user-card">
      <div class="user-info">
        <div class="avatar">
          <el-avatar :size="60" :src="userStore.user?.avatar">
            {{ userStore.user?.username?.charAt(0) }}
          </el-avatar>
        </div>
        <div class="user-details">
          <h3>{{ userStore.user?.username || '用户' }}</h3>
          <p class="user-level">{{ userStore.user?.level || 'VIP会员' }}</p>
        </div>
        <div class="user-balance">
          <div class="balance-amount">¥{{ userStore.user?.balance || '0.00' }}</div>
          <div class="balance-label">账户余额</div>
        </div>
      </div>
    </div>

    <!-- 快捷功能 -->
    <div class="quick-actions">
      <h3>快捷功能</h3>
      <div class="action-grid">
        <div class="action-item" @click="navigateTo('/mobile/betting')">
          <el-icon><Money /></el-icon>
          <span>立即投注</span>
        </div>
        <div class="action-item" @click="navigateTo('/mobile/lottery')">
          <el-icon><Trophy /></el-icon>
          <span>彩票开奖</span>
        </div>
        <div class="action-item" @click="navigateTo('/mobile/chat')">
          <el-icon><ChatDotRound /></el-icon>
          <span>聊天室</span>
        </div>
        <div class="action-item" @click="showRecharge = true">
          <el-icon><Wallet /></el-icon>
          <span>充值</span>
        </div>
      </div>
    </div>

    <!-- 最新开奖 -->
    <div class="latest-results">
      <div class="section-header">
        <h3>最新开奖</h3>
        <el-button type="text" @click="navigateTo('/mobile/lottery')">查看更多</el-button>
      </div>
      <div class="results-list">
        <div v-for="result in latestResults" :key="result.id" class="result-item">
          <div class="result-info">
            <div class="result-name">{{ result.name }}</div>
            <div class="result-period">第{{ result.period }}期</div>
          </div>
          <div class="result-numbers">
            <span v-for="number in result.numbers" :key="number" class="number-ball">
              {{ number }}
            </span>
          </div>
          <div class="result-time">{{ formatTime(result.time) }}</div>
        </div>
      </div>
    </div>

    <!-- 热门推荐 -->
    <div class="hot-recommendations">
      <div class="section-header">
        <h3>热门推荐</h3>
      </div>
      <div class="recommendations-list">
        <div v-for="item in hotRecommendations" :key="item.id" class="recommendation-item">
          <div class="recommendation-content">
            <h4>{{ item.title }}</h4>
            <p>{{ item.description }}</p>
            <div class="recommendation-meta">
              <span class="odds">赔率: {{ item.odds }}</span>
              <span class="popularity">热度: {{ item.popularity }}%</span>
            </div>
          </div>
          <el-button type="primary" size="small" @click="betOnRecommendation(item)">
            投注
          </el-button>
        </div>
      </div>
    </div>

    <!-- 充值弹窗 -->
    <el-dialog
      v-model="showRecharge"
      title="账户充值"
      width="90%"
      class="mobile-dialog">
      <div class="recharge-content">
        <div class="recharge-amounts">
          <div class="amount-item" 
               v-for="amount in rechargeAmounts" 
               :key="amount"
               :class="{ active: selectedAmount === amount }"
               @click="selectedAmount = amount">
            ¥{{ amount }}
          </div>
        </div>
        <div class="custom-amount">
          <el-input
            v-model="customAmount"
            placeholder="自定义金额"
            type="number"
            :min="1"
            :max="10000">
            <template #prefix>¥</template>
          </el-input>
        </div>
        <div class="recharge-methods">
          <h4>支付方式</h4>
          <div class="method-list">
            <div class="method-item" 
                 v-for="method in paymentMethods" 
                 :key="method.id"
                 :class="{ active: selectedMethod === method.id }"
                 @click="selectedMethod = method.id">
              <el-icon><component :is="method.icon" /></el-icon>
              <span>{{ method.name }}</span>
            </div>
          </div>
        </div>
        <div class="recharge-actions">
          <el-button @click="showRecharge = false">取消</el-button>
          <el-button type="primary" @click="handleRecharge">确认充值</el-button>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { Money, Trophy, ChatDotRound, Wallet } from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'
import { ElMessage } from 'element-plus'

const router = useRouter()
const userStore = useUserStore()

// 响应式数据
const showRecharge = ref(false)
const selectedAmount = ref(100)
const customAmount = ref('')
const selectedMethod = ref('alipay')

// 充值金额选项
const rechargeAmounts = [50, 100, 200, 500, 1000, 2000]

// 支付方式
const paymentMethods = [
  { id: 'alipay', name: '支付宝', icon: 'CreditCard' },
  { id: 'wechat', name: '微信支付', icon: 'CreditCard' },
  { id: 'bank', name: '银行卡', icon: 'CreditCard' }
]

// 最新开奖数据
const latestResults = ref([
  {
    id: 1,
    name: '双色球',
    period: '2023001',
    numbers: ['03', '12', '18', '25', '31', '33'],
    time: new Date().toISOString()
  },
  {
    id: 2,
    name: '大乐透',
    period: '2023001',
    numbers: ['05', '08', '15', '22', '28'],
    time: new Date(Date.now() - 3600000).toISOString()
  }
])

// 热门推荐数据
const hotRecommendations = ref([
  {
    id: 1,
    title: '竞彩足球推荐',
    description: '今日热门比赛分析',
    odds: '2.5',
    popularity: 85
  },
  {
    id: 2,
    title: '双色球号码推荐',
    description: '专家精选号码组合',
    odds: '1.8',
    popularity: 92
  }
])

// 方法
const navigateTo = (path) => {
  router.push(path)
}

const formatTime = (time) => {
  const date = new Date(time)
  return date.toLocaleString('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

const betOnRecommendation = (item) => {
  ElMessage.success(`已选择投注: ${item.title}`)
  navigateTo('/mobile/betting')
}

const handleRecharge = () => {
  const amount = customAmount.value || selectedAmount.value
  if (amount < 1) {
    ElMessage.error('充值金额不能少于1元')
    return
  }
  
  ElMessage.success(`充值请求已提交: ¥${amount}`)
  showRecharge.value = false
}

// 生命周期
onMounted(() => {
  // 加载用户数据
  userStore.init()
})
</script>

<style scoped>
.mobile-home {
  padding: 16px;
  background-color: #f5f5f5;
  min-height: 100vh;
}

.user-card {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 12px;
  padding: 20px;
  margin-bottom: 20px;
  color: white;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 16px;
}

.avatar {
  flex-shrink: 0;
}

.user-details {
  flex: 1;
}

.user-details h3 {
  margin: 0 0 4px 0;
  font-size: 18px;
  font-weight: 600;
}

.user-level {
  margin: 0;
  font-size: 14px;
  opacity: 0.9;
}

.user-balance {
  text-align: right;
}

.balance-amount {
  font-size: 24px;
  font-weight: 700;
  margin-bottom: 4px;
}

.balance-label {
  font-size: 12px;
  opacity: 0.8;
}

.quick-actions {
  margin-bottom: 24px;
}

.quick-actions h3 {
  margin: 0 0 16px 0;
  font-size: 18px;
  color: #333;
}

.action-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
}

.action-item {
  background: white;
  border-radius: 12px;
  padding: 20px 12px;
  text-align: center;
  cursor: pointer;
  transition: all 0.3s;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.action-item:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

.action-item .el-icon {
  font-size: 24px;
  color: #667eea;
  margin-bottom: 8px;
}

.action-item span {
  display: block;
  font-size: 12px;
  color: #666;
  font-weight: 500;
}

.latest-results,
.hot-recommendations {
  background: white;
  border-radius: 12px;
  padding: 16px;
  margin-bottom: 20px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.section-header h3 {
  margin: 0;
  font-size: 18px;
  color: #333;
}

.results-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.result-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  background: #f8f9fa;
  border-radius: 8px;
}

.result-info {
  flex: 1;
}

.result-name {
  font-weight: 600;
  color: #333;
  margin-bottom: 4px;
}

.result-period {
  font-size: 12px;
  color: #666;
}

.result-numbers {
  display: flex;
  gap: 4px;
}

.number-ball {
  width: 24px;
  height: 24px;
  background: #667eea;
  color: white;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 600;
}

.result-time {
  font-size: 12px;
  color: #999;
}

.recommendations-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.recommendation-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  background: #f8f9fa;
  border-radius: 8px;
}

.recommendation-content {
  flex: 1;
}

.recommendation-content h4 {
  margin: 0 0 4px 0;
  font-size: 14px;
  color: #333;
}

.recommendation-content p {
  margin: 0 0 8px 0;
  font-size: 12px;
  color: #666;
}

.recommendation-meta {
  display: flex;
  gap: 12px;
  font-size: 11px;
}

.odds {
  color: #667eea;
  font-weight: 600;
}

.popularity {
  color: #ff6b6b;
  font-weight: 600;
}

/* 充值弹窗样式 */
.recharge-content {
  padding: 16px 0;
}

.recharge-amounts {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  margin-bottom: 20px;
}

.amount-item {
  padding: 16px;
  text-align: center;
  border: 2px solid #e0e0e0;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s;
  font-weight: 600;
}

.amount-item.active {
  border-color: #667eea;
  background: #f0f4ff;
  color: #667eea;
}

.custom-amount {
  margin-bottom: 20px;
}

.recharge-methods h4 {
  margin: 0 0 12px 0;
  font-size: 16px;
  color: #333;
}

.method-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.method-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  border: 2px solid #e0e0e0;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s;
}

.method-item.active {
  border-color: #667eea;
  background: #f0f4ff;
}

.recharge-actions {
  display: flex;
  gap: 12px;
  margin-top: 20px;
}

.recharge-actions .el-button {
  flex: 1;
}

/* 响应式设计 */
@media (max-width: 480px) {
  .mobile-home {
    padding: 12px;
  }
  
  .action-grid {
    grid-template-columns: repeat(2, 1fr);
    gap: 12px;
  }
  
  .action-item {
    padding: 16px 8px;
  }
  
  .recharge-amounts {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
