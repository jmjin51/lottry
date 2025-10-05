<template>
  <div class="user-details">
    <h2>用户详情</h2>
    <div class="user-info">
      <p>用户ID: {{ userId }}</p>
      <p>用户名: {{ userInfo.username }}</p>
      <p>邮箱: {{ userInfo.email }}</p>
      <p>手机: {{ userInfo.mobile }}</p>
      <p>余额: {{ userInfo.money }}</p>
      <p>积分: {{ userInfo.points }}</p>
      <p>等级: {{ userInfo.level }}</p>
      <p>状态: {{ userInfo.status }}</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const userId = ref(route.params.id)
const userInfo = ref({
  username: '',
  email: '',
  mobile: '',
  money: 0,
  points: 0,
  level: '',
  status: ''
})

onMounted(() => {
  // 获取用户详情数据
  console.log('加载用户详情:', userId.value)
})
</script>

<style scoped>
.user-details {
  padding: 20px;
}

.user-info {
  background: #f5f5f5;
  padding: 20px;
  border-radius: 8px;
}

.user-info p {
  margin: 10px 0;
  font-size: 16px;
}
</style>
