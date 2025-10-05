<template>
  <div class="user-balances">
    <h2>用户余额</h2>
    <div class="balances-container">
      <el-table :data="balances" style="width: 100%">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="user" label="用户" width="120" />
        <el-table-column prop="balance" label="余额" width="100" />
        <el-table-column prop="frozen_amount" label="冻结金额" width="100" />
        <el-table-column prop="total_deposit" label="总充值" width="100" />
        <el-table-column prop="total_withdraw" label="总提现" width="100" />
        <el-table-column prop="last_updated" label="最后更新" width="180" />
      </el-table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'

const balances = ref([])

onMounted(() => {
  // 获取用户余额数据
  console.log('加载用户余额')
})
</script>

<style scoped>
.user-balances {
  padding: 20px;
}

.balances-container {
  margin-top: 20px;
}
</style>
