<template>
  <div class="mobile-betting">
    <!-- 彩票选择 -->
    <div class="lottery-selector">
      <el-select v-model="selectedLottery" placeholder="选择彩票类型" class="lottery-select">
        <el-option
          v-for="lottery in lotteries"
          :key="lottery.id"
          :label="lottery.name"
          :value="lottery.id">
        </el-option>
      </el-select>
    </div>

    <!-- 投注方式选择 -->
    <div class="betting-methods">
      <div class="method-tabs">
        <div class="tab-item" 
             v-for="method in bettingMethods" 
             :key="method.id"
             :class="{ active: selectedMethod === method.id }"
             @click="selectedMethod = method.id">
          {{ method.name }}
        </div>
      </div>
    </div>

    <!-- 投注内容 -->
    <div class="betting-content">
      <!-- 单式投注 -->
      <div v-if="selectedMethod === 'single'" class="single-betting">
        <div class="number-input">
          <h4>选择号码</h4>
          <div class="number-grid">
            <div v-for="number in availableNumbers" 
                 :key="number" 
                 class="number-item"
                 :class="{ selected: selectedNumbers.includes(number) }"
                 @click="toggleNumber(number)">
              {{ number }}
            </div>
          </div>
        </div>
        <div class="selected-numbers">
          <h4>已选号码</h4>
          <div class="selected-list">
            <span v-for="number in selectedNumbers" 
                  :key="number" 
                  class="selected-number"
                  @click="removeNumber(number)">
              {{ number }}
            </span>
          </div>
        </div>
      </div>

      <!-- 复式投注 -->
      <div v-if="selectedMethod === 'multiple'" class="multiple-betting">
        <div class="number-input">
          <h4>选择号码 (复式)</h4>
          <div class="number-grid">
            <div v-for="number in availableNumbers" 
                 :key="number" 
                 class="number-item"
                 :class="{ selected: selectedNumbers.includes(number) }"
                 @click="toggleNumber(number)">
              {{ number }}
            </div>
          </div>
        </div>
        <div class="betting-info">
          <div class="info-item">
            <span>已选号码: {{ selectedNumbers.length }}个</span>
          </div>
          <div class="info-item">
            <span>投注注数: {{ calculateBetCount() }}注</span>
          </div>
        </div>
      </div>

      <!-- 胆拖投注 -->
      <div v-if="selectedMethod === 'dantuo'" class="dantuo-betting">
        <div class="dan-numbers">
          <h4>胆码 (必选)</h4>
          <div class="number-grid">
            <div v-for="number in availableNumbers" 
                 :key="number" 
                 class="number-item"
                 :class="{ selected: danNumbers.includes(number) }"
                 @click="toggleDanNumber(number)">
              {{ number }}
            </div>
          </div>
        </div>
        <div class="tuo-numbers">
          <h4>拖码 (可选)</h4>
          <div class="number-grid">
            <div v-for="number in availableNumbers" 
                 :key="number" 
                 class="number-item"
                 :class="{ selected: tuoNumbers.includes(number) }"
                 @click="toggleTuoNumber(number)">
              {{ number }}
            </div>
          </div>
        </div>
        <div class="betting-info">
          <div class="info-item">
            <span>胆码: {{ danNumbers.length }}个</span>
          </div>
          <div class="info-item">
            <span>拖码: {{ tuoNumbers.length }}个</span>
          </div>
          <div class="info-item">
            <span>投注注数: {{ calculateDantuoCount() }}注</span>
          </div>
        </div>
      </div>
    </div>

    <!-- 投注设置 -->
    <div class="betting-settings">
      <div class="setting-item">
        <label>投注期号</label>
        <el-input v-model="bettingPeriod" readonly />
      </div>
      <div class="setting-item">
        <label>投注倍数</label>
        <el-input-number v-model="bettingMultiple" :min="1" :max="99" />
      </div>
      <div class="setting-item">
        <label>单注金额</label>
        <el-input-number v-model="singleAmount" :min="2" :max="10000" :step="2" />
      </div>
    </div>

    <!-- 投注汇总 -->
    <div class="betting-summary">
      <div class="summary-item">
        <span>投注注数:</span>
        <span>{{ totalBetCount }}注</span>
      </div>
      <div class="summary-item">
        <span>投注倍数:</span>
        <span>{{ bettingMultiple }}倍</span>
      </div>
      <div class="summary-item">
        <span>单注金额:</span>
        <span>¥{{ singleAmount }}</span>
      </div>
      <div class="summary-item total">
        <span>投注总额:</span>
        <span>¥{{ totalAmount }}</span>
      </div>
    </div>

    <!-- 投注按钮 -->
    <div class="betting-actions">
      <el-button @click="clearSelection">清空选择</el-button>
      <el-button type="primary" @click="submitBet" :disabled="!canSubmit">
        确认投注
      </el-button>
    </div>

    <!-- 投注确认弹窗 -->
    <el-dialog
      v-model="showConfirm"
      title="投注确认"
      width="90%"
      class="mobile-dialog">
      <div class="confirm-content">
        <div class="confirm-item">
          <span>彩票类型:</span>
          <span>{{ getLotteryName() }}</span>
        </div>
        <div class="confirm-item">
          <span>投注方式:</span>
          <span>{{ getMethodName() }}</span>
        </div>
        <div class="confirm-item">
          <span>投注期号:</span>
          <span>第{{ bettingPeriod }}期</span>
        </div>
        <div class="confirm-item">
          <span>投注号码:</span>
          <div class="confirm-numbers">
            <span v-for="number in selectedNumbers" :key="number" class="confirm-number">
              {{ number }}
            </span>
          </div>
        </div>
        <div class="confirm-item">
          <span>投注注数:</span>
          <span>{{ totalBetCount }}注</span>
        </div>
        <div class="confirm-item">
          <span>投注倍数:</span>
          <span>{{ bettingMultiple }}倍</span>
        </div>
        <div class="confirm-item total">
          <span>投注总额:</span>
          <span>¥{{ totalAmount }}</span>
        </div>
      </div>
      <template #footer>
        <el-button @click="showConfirm = false">取消</el-button>
        <el-button type="primary" @click="confirmBet">确认投注</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'

const route = useRoute()

// 响应式数据
const selectedLottery = ref(1)
const selectedMethod = ref('single')
const selectedNumbers = ref([])
const danNumbers = ref([])
const tuoNumbers = ref([])
const bettingPeriod = ref('2023001')
const bettingMultiple = ref(1)
const singleAmount = ref(2)
const showConfirm = ref(false)

// 彩票数据
const lotteries = ref([
  { id: 1, name: '双色球' },
  { id: 2, name: '大乐透' },
  { id: 3, name: '福彩3D' },
  { id: 4, name: '排列3' }
])

// 投注方式
const bettingMethods = [
  { id: 'single', name: '单式' },
  { id: 'multiple', name: '复式' },
  { id: 'dantuo', name: '胆拖' }
]

// 可用号码
const availableNumbers = ref([])

// 计算属性
const totalBetCount = computed(() => {
  if (selectedMethod.value === 'single') {
    return selectedNumbers.value.length
  } else if (selectedMethod.value === 'multiple') {
    return calculateBetCount()
  } else if (selectedMethod.value === 'dantuo') {
    return calculateDantuoCount()
  }
  return 0
})

const totalAmount = computed(() => {
  return totalBetCount.value * bettingMultiple.value * singleAmount.value
})

const canSubmit = computed(() => {
  return selectedNumbers.value.length > 0 && totalAmount.value > 0
})

// 方法
const toggleNumber = (number) => {
  const index = selectedNumbers.value.indexOf(number)
  if (index > -1) {
    selectedNumbers.value.splice(index, 1)
  } else {
    selectedNumbers.value.push(number)
  }
}

const toggleDanNumber = (number) => {
  const index = danNumbers.value.indexOf(number)
  if (index > -1) {
    danNumbers.value.splice(index, 1)
  } else {
    danNumbers.value.push(number)
  }
}

const toggleTuoNumber = (number) => {
  const index = tuoNumbers.value.indexOf(number)
  if (index > -1) {
    tuoNumbers.value.splice(index, 1)
  } else {
    tuoNumbers.value.push(number)
  }
}

const removeNumber = (number) => {
  const index = selectedNumbers.value.indexOf(number)
  if (index > -1) {
    selectedNumbers.value.splice(index, 1)
  }
}

const calculateBetCount = () => {
  // 复式投注计算逻辑
  const n = selectedNumbers.value.length
  const r = 6 // 双色球需要6个红球
  if (n < r) return 0
  
  let result = 1
  for (let i = 0; i < r; i++) {
    result *= (n - i)
  }
  for (let i = 1; i <= r; i++) {
    result /= i
  }
  return result
}

const calculateDantuoCount = () => {
  const danCount = danNumbers.value.length
  const tuoCount = tuoNumbers.value.length
  const needCount = 6 - danCount // 双色球需要6个红球
  
  if (danCount >= 6 || tuoCount < needCount) return 0
  
  let result = 1
  for (let i = 0; i < needCount; i++) {
    result *= (tuoCount - i)
  }
  for (let i = 1; i <= needCount; i++) {
    result /= i
  }
  return result
}

const clearSelection = () => {
  selectedNumbers.value = []
  danNumbers.value = []
  tuoNumbers.value = []
}

const submitBet = () => {
  if (!canSubmit.value) {
    ElMessage.error('请选择投注号码')
    return
  }
  showConfirm.value = true
}

const confirmBet = () => {
  ElMessage.success('投注成功！')
  showConfirm.value = false
  clearSelection()
}

const getLotteryName = () => {
  const lottery = lotteries.value.find(l => l.id === selectedLottery.value)
  return lottery ? lottery.name : ''
}

const getMethodName = () => {
  const method = bettingMethods.find(m => m.id === selectedMethod.value)
  return method ? method.name : ''
}

// 监听器
watch(selectedLottery, (newLottery) => {
  // 根据彩票类型设置可用号码
  if (newLottery === 1) { // 双色球
    availableNumbers.value = Array.from({ length: 33 }, (_, i) => i + 1)
  } else if (newLottery === 2) { // 大乐透
    availableNumbers.value = Array.from({ length: 35 }, (_, i) => i + 1)
  } else if (newLottery === 3) { // 福彩3D
    availableNumbers.value = Array.from({ length: 10 }, (_, i) => i)
  } else if (newLottery === 4) { // 排列3
    availableNumbers.value = Array.from({ length: 10 }, (_, i) => i)
  }
  
  // 清空选择
  clearSelection()
})

// 生命周期
onMounted(() => {
  // 初始化可用号码
  availableNumbers.value = Array.from({ length: 33 }, (_, i) => i + 1)
  
  // 从路由参数获取彩票类型
  if (route.query.lottery) {
    selectedLottery.value = parseInt(route.query.lottery)
  }
})
</script>

<style scoped>
.mobile-betting {
  padding: 16px;
  background-color: #f5f5f5;
  min-height: 100vh;
}

.lottery-selector {
  margin-bottom: 20px;
}

.lottery-select {
  width: 100%;
}

.betting-methods {
  background: white;
  border-radius: 12px;
  padding: 16px;
  margin-bottom: 20px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.method-tabs {
  display: flex;
  gap: 8px;
}

.tab-item {
  flex: 1;
  text-align: center;
  padding: 12px;
  border: 2px solid #e0e0e0;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s;
  font-weight: 500;
}

.tab-item.active {
  border-color: #667eea;
  background: #f0f4ff;
  color: #667eea;
}

.betting-content {
  background: white;
  border-radius: 12px;
  padding: 16px;
  margin-bottom: 20px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.number-input h4,
.dan-numbers h4,
.tuo-numbers h4 {
  margin: 0 0 12px 0;
  font-size: 16px;
  color: #333;
}

.number-grid {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 8px;
  margin-bottom: 16px;
}

.number-item {
  aspect-ratio: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 2px solid #e0e0e0;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s;
  font-weight: 600;
  background: white;
}

.number-item:hover {
  border-color: #667eea;
  background: #f0f4ff;
}

.number-item.selected {
  border-color: #667eea;
  background: #667eea;
  color: white;
}

.selected-numbers {
  margin-top: 16px;
}

.selected-numbers h4 {
  margin: 0 0 12px 0;
  font-size: 16px;
  color: #333;
}

.selected-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.selected-number {
  padding: 8px 12px;
  background: #667eea;
  color: white;
  border-radius: 20px;
  font-size: 14px;
  cursor: pointer;
  transition: all 0.3s;
}

.selected-number:hover {
  background: #5a6fd8;
}

.betting-info {
  background: #f8f9fa;
  border-radius: 8px;
  padding: 12px;
  margin-top: 16px;
}

.info-item {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
  font-size: 14px;
}

.info-item:last-child {
  margin-bottom: 0;
}

.betting-settings {
  background: white;
  border-radius: 12px;
  padding: 16px;
  margin-bottom: 20px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.setting-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.setting-item:last-child {
  margin-bottom: 0;
}

.setting-item label {
  font-weight: 500;
  color: #333;
  min-width: 80px;
}

.betting-summary {
  background: white;
  border-radius: 12px;
  padding: 16px;
  margin-bottom: 20px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.summary-item {
  display: flex;
  justify-content: space-between;
  margin-bottom: 12px;
  font-size: 14px;
}

.summary-item:last-child {
  margin-bottom: 0;
}

.summary-item.total {
  font-weight: 600;
  font-size: 16px;
  color: #667eea;
  padding-top: 12px;
  border-top: 1px solid #e0e0e0;
}

.betting-actions {
  display: flex;
  gap: 12px;
}

.betting-actions .el-button {
  flex: 1;
}

/* 投注确认弹窗样式 */
.confirm-content {
  padding: 16px 0;
}

.confirm-item {
  display: flex;
  justify-content: space-between;
  margin-bottom: 12px;
  font-size: 14px;
}

.confirm-item:last-child {
  margin-bottom: 0;
}

.confirm-item.total {
  font-weight: 600;
  font-size: 16px;
  color: #667eea;
  padding-top: 12px;
  border-top: 1px solid #e0e0e0;
}

.confirm-numbers {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.confirm-number {
  padding: 4px 8px;
  background: #667eea;
  color: white;
  border-radius: 12px;
  font-size: 12px;
}

/* 响应式设计 */
@media (max-width: 480px) {
  .mobile-betting {
    padding: 12px;
  }
  
  .number-grid {
    grid-template-columns: repeat(5, 1fr);
    gap: 6px;
  }
  
  .number-item {
    font-size: 14px;
  }
  
  .setting-item {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }
  
  .setting-item label {
    min-width: auto;
  }
}
</style>
