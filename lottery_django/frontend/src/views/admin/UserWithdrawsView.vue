<template>
  <div class="user-withdraws">
    <h2>用户提现</h2>
    <div class="withdraws-container">
      <el-table :data="withdraws" style="width: 100%">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="user" label="用户" width="120" />
        <el-table-column prop="amount" label="金额" width="100" />
        <el-table-column prop="status" label="状态" width="100" />
        <el-table-column prop="description" label="描述" />
        <el-table-column prop="created_at" label="时间" width="180" />
      </el-table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'

const withdraws = ref([])

onMounted(() => {
  // 获取用户提现数据
  console.log('加载用户提现')
})
</script>

<style scoped>
.user-withdraws {
  padding: 20px;
}

.withdraws-container {
  margin-top: 20px;
}
</style>
