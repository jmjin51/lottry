<template>
  <div class="profile-view">
    <h2>个人资料</h2>
    <div class="profile-container">
      <el-form :model="profile" label-width="120px">
        <el-form-item label="用户名">
          <el-input v-model="profile.username" disabled />
        </el-form-item>
        <el-form-item label="邮箱">
          <el-input v-model="profile.email" />
        </el-form-item>
        <el-form-item label="手机号">
          <el-input v-model="profile.mobile" />
        </el-form-item>
        <el-form-item label="真实姓名">
          <el-input v-model="profile.real_name" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="updateProfile">保存</el-button>
        </el-form-item>
      </el-form>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'

const profile = ref({
  username: '',
  email: '',
  mobile: '',
  real_name: ''
})

const updateProfile = () => {
  console.log('更新个人资料')
}

onMounted(() => {
  // 获取个人资料数据
  console.log('加载个人资料')
})
</script>

<style scoped>
.profile-view {
  padding: 20px;
}

.profile-container {
  margin-top: 20px;
  max-width: 600px;
}
</style>
