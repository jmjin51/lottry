<template>
  <div class="permissions-view">
    <h2>权限管理</h2>
    <div class="permissions-container">
      <el-table :data="permissions" style="width: 100%">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="name" label="权限名称" width="150" />
        <el-table-column prop="codename" label="代码名" width="150" />
        <el-table-column prop="content_type" label="内容类型" width="150" />
        <el-table-column prop="description" label="描述" />
      </el-table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'

const permissions = ref([])

onMounted(() => {
  // 获取权限数据
  console.log('加载权限数据')
})
</script>

<style scoped>
.permissions-view {
  padding: 20px;
}

.permissions-container {
  margin-top: 20px;
}
</style>
