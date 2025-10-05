<template>
  <div class="mobile-lottery">
    <!-- 彩票类型选择 -->
    <div class="lottery-tabs">
      <div class="tab-item" 
           v-for="tab in lotteryTabs" 
           :key="tab.id"
           :class="{ active: activeTab === tab.id }"
           @click="activeTab = tab.id">
        {{ tab.name }}
      </div>
    </div>

    <!-- 彩票列表 -->
    <div class="lottery-list">
      <div v-for="lottery in filteredLotteries" :key="lottery.id" class="lottery-item">
        <div class="lottery-header">
          <div class="lottery-info">
            <h3>{{ lottery.name }}</h3>
            <p class="lottery-desc">{{ lottery.description }}</p>
          </div>
          <div class="lottery-status">
            <el-tag :type="lottery.status === 'selling' ? 'success' : 'info'">
              {{ lottery.status === 'selling' ? '销售中' : '已停售' }}
            </el-tag>
          </div>
        </div>
        
        <div class="lottery-details">
          <div class="detail-item">
            <span class="label">期号:</span>
            <span class="value">第{{ lottery.period }}期</span>
          </div>
          <div class="detail-item">
            <span class="label">开奖时间:</span>
            <span class="value">{{ formatTime(lottery.drawTime) }}</span>
          </div>
          <div class="detail-item">
            <span class="label">销售截止:</span>
            <span class="value">{{ formatTime(lottery.saleEnd) }}</span>
          </div>
        </div>

        <!-- 最新开奖结果 -->
        <div v-if="lottery.latestResult" class="latest-result">
          <h4>最新开奖结果</h4>
          <div class="result-numbers">
            <span v-for="number in lottery.latestResult.numbers" 
                  :key="number" 
                  class="number-ball"
                  :class="getNumberClass(number)">
              {{ number }}
            </span>
          </div>
          <div class="result-info">
            <span class="result-period">第{{ lottery.latestResult.period }}期</span>
            <span class="result-time">{{ formatTime(lottery.latestResult.time) }}</span>
          </div>
        </div>

        <div class="lottery-actions">
          <el-button type="primary" @click="goToBetting(lottery)">
            立即投注
          </el-button>
          <el-button @click="viewHistory(lottery)">
            历史开奖
          </el-button>
        </div>
      </div>
    </div>

    <!-- 历史开奖弹窗 -->
    <el-dialog
      v-model="showHistory"
      :title="`${selectedLottery?.name} - 历史开奖`"
      width="95%"
      class="mobile-dialog">
      <div class="history-content">
        <div class="history-list">
          <div v-for="result in historyResults" :key="result.id" class="history-item">
            <div class="history-header">
              <span class="period">第{{ result.period }}期</span>
              <span class="time">{{ formatTime(result.time) }}</span>
            </div>
            <div class="history-numbers">
              <span v-for="number in result.numbers" 
                    :key="number" 
                    class="number-ball"
                    :class="getNumberClass(number)">
                {{ number }}
              </span>
            </div>
          </div>
        </div>
        <div v-if="historyResults.length === 0" class="no-history">
          暂无历史开奖数据
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

const router = useRouter()

// 响应式数据
const activeTab = ref('all')
const showHistory = ref(false)
const selectedLottery = ref(null)
const historyResults = ref([])

// 彩票类型标签
const lotteryTabs = [
  { id: 'all', name: '全部' },
  { id: 'ssq', name: '双色球' },
  { id: 'dlt', name: '大乐透' },
  { id: 'fc3d', name: '福彩3D' },
  { id: 'pl3', name: '排列3' },
  { id: 'pl5', name: '排列5' }
]

// 彩票数据
const lotteries = ref([
  {
    id: 1,
    name: '双色球',
    type: 'ssq',
    description: '每周二、四、日开奖',
    period: '2023001',
    status: 'selling',
    drawTime: new Date(Date.now() + 3600000).toISOString(),
    saleEnd: new Date(Date.now() + 1800000).toISOString(),
    latestResult: {
      period: '2023000',
      numbers: ['03', '12', '18', '25', '31', '33'],
      time: new Date(Date.now() - 86400000).toISOString()
    }
  },
  {
    id: 2,
    name: '大乐透',
    type: 'dlt',
    description: '每周一、三、六开奖',
    period: '2023001',
    status: 'selling',
    drawTime: new Date(Date.now() + 7200000).toISOString(),
    saleEnd: new Date(Date.now() + 5400000).toISOString(),
    latestResult: {
      period: '2023000',
      numbers: ['05', '08', '15', '22', '28'],
      time: new Date(Date.now() - 172800000).toISOString()
    }
  },
  {
    id: 3,
    name: '福彩3D',
    type: 'fc3d',
    description: '每日开奖',
    period: '2023001',
    status: 'selling',
    drawTime: new Date(Date.now() + 1800000).toISOString(),
    saleEnd: new Date(Date.now() + 900000).toISOString(),
    latestResult: {
      period: '2023000',
      numbers: ['1', '5', '8'],
      time: new Date(Date.now() - 86400000).toISOString()
    }
  },
  {
    id: 4,
    name: '排列3',
    type: 'pl3',
    description: '每日开奖',
    period: '2023001',
    status: 'selling',
    drawTime: new Date(Date.now() + 1800000).toISOString(),
    saleEnd: new Date(Date.now() + 900000).toISOString(),
    latestResult: {
      period: '2023000',
      numbers: ['2', '7', '9'],
      time: new Date(Date.now() - 86400000).toISOString()
    }
  }
])

// 计算属性
const filteredLotteries = computed(() => {
  if (activeTab.value === 'all') {
    return lotteries.value
  }
  return lotteries.value.filter(lottery => lottery.type === activeTab.value)
})

// 方法
const formatTime = (time) => {
  const date = new Date(time)
  return date.toLocaleString('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

const getNumberClass = (number) => {
  const num = parseInt(number)
  if (num <= 10) return 'red'
  if (num <= 20) return 'blue'
  if (num <= 30) return 'green'
  return 'purple'
}

const goToBetting = (lottery) => {
  ElMessage.success(`选择投注: ${lottery.name}`)
  router.push({
    path: '/mobile/betting',
    query: { lottery: lottery.id }
  })
}

const viewHistory = async (lottery) => {
  selectedLottery.value = lottery
  showHistory.value = true
  
  // 模拟加载历史数据
  historyResults.value = [
    {
      id: 1,
      period: '2023000',
      numbers: lottery.latestResult.numbers,
      time: lottery.latestResult.time
    },
    {
      id: 2,
      period: '2022999',
      numbers: ['01', '05', '12', '18', '25', '30'],
      time: new Date(Date.now() - 172800000).toISOString()
    },
    {
      id: 3,
      period: '2022998',
      numbers: ['02', '08', '15', '22', '28', '33'],
      time: new Date(Date.now() - 259200000).toISOString()
    }
  ]
}

// 生命周期
onMounted(() => {
  // 初始化数据
})
</script>

<style scoped>
.mobile-lottery {
  padding: 16px;
  background-color: #f5f5f5;
  min-height: 100vh;
}

.lottery-tabs {
  display: flex;
  background: white;
  border-radius: 12px;
  padding: 4px;
  margin-bottom: 20px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  overflow-x: auto;
}

.tab-item {
  flex: 1;
  text-align: center;
  padding: 12px 8px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s;
  font-size: 14px;
  font-weight: 500;
  color: #666;
  white-space: nowrap;
}

.tab-item.active {
  background: #667eea;
  color: white;
}

.lottery-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.lottery-item {
  background: white;
  border-radius: 12px;
  padding: 16px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.lottery-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 12px;
}

.lottery-info h3 {
  margin: 0 0 4px 0;
  font-size: 18px;
  color: #333;
}

.lottery-desc {
  margin: 0;
  font-size: 12px;
  color: #666;
}

.lottery-details {
  margin-bottom: 16px;
}

.detail-item {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
  font-size: 14px;
}

.detail-item .label {
  color: #666;
}

.detail-item .value {
  color: #333;
  font-weight: 500;
}

.latest-result {
  background: #f8f9fa;
  border-radius: 8px;
  padding: 12px;
  margin-bottom: 16px;
}

.latest-result h4 {
  margin: 0 0 12px 0;
  font-size: 14px;
  color: #333;
}

.result-numbers {
  display: flex;
  gap: 8px;
  margin-bottom: 8px;
  flex-wrap: wrap;
}

.number-ball {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  font-weight: 600;
  color: white;
}

.number-ball.red {
  background: #ff4757;
}

.number-ball.blue {
  background: #3742fa;
}

.number-ball.green {
  background: #2ed573;
}

.number-ball.purple {
  background: #a55eea;
}

.result-info {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  color: #666;
}

.lottery-actions {
  display: flex;
  gap: 12px;
}

.lottery-actions .el-button {
  flex: 1;
}

/* 历史开奖弹窗样式 */
.history-content {
  max-height: 60vh;
  overflow-y: auto;
}

.history-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.history-item {
  background: #f8f9fa;
  border-radius: 8px;
  padding: 12px;
}

.history-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
  font-size: 12px;
  color: #666;
}

.history-numbers {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.history-numbers .number-ball {
  width: 28px;
  height: 28px;
  font-size: 12px;
}

.no-history {
  text-align: center;
  color: #999;
  padding: 40px 0;
}

/* 响应式设计 */
@media (max-width: 480px) {
  .mobile-lottery {
    padding: 12px;
  }
  
  .lottery-tabs {
    padding: 2px;
  }
  
  .tab-item {
    padding: 10px 6px;
    font-size: 12px;
  }
  
  .lottery-item {
    padding: 12px;
  }
  
  .result-numbers {
    gap: 6px;
  }
  
  .number-ball {
    width: 28px;
    height: 28px;
    font-size: 12px;
  }
}
</style>
