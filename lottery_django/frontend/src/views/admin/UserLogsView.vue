<template>
  <div class="user-logs">
    <h2>用户日志</h2>
    <div class="logs-container">
      <el-table :data="logs" style="width: 100%">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="user" label="用户" width="120" />
        <el-table-column prop="action" label="操作" width="150" />
        <el-table-column prop="description" label="描述" />
        <el-table-column prop="ip_address" label="IP地址" width="120" />
        <el-table-column prop="created_at" label="时间" width="180" />
      </el-table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'

const logs = ref([])

onMounted(() => {
  // 获取用户日志数据
  console.log('加载用户日志')
})
</script>

<style scoped>
.user-logs {
  padding: 20px;
}

.logs-container {
  margin-top: 20px;
}
</style>
