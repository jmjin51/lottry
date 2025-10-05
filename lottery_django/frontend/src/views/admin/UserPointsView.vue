<template>
  <div class="user-points">
    <h2>用户积分</h2>
    <div class="points-container">
      <el-table :data="points" style="width: 100%">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="user" label="用户" width="120" />
        <el-table-column prop="points" label="积分" width="100" />
        <el-table-column prop="type" label="类型" width="100" />
        <el-table-column prop="description" label="描述" />
        <el-table-column prop="created_at" label="时间" width="180" />
      </el-table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'

const points = ref([])

onMounted(() => {
  // 获取用户积分数据
  console.log('加载用户积分')
})
</script>

<style scoped>
.user-points {
  padding: 20px;
}

.points-container {
  margin-top: 20px;
}
</style>
