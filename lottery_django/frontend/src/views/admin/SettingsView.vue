<template>
  <div class="settings-view">
    <h2>系统设置</h2>
    <div class="settings-container">
      <el-tabs v-model="activeTab">
        <el-tab-pane label="基本设置" name="basic">
          <el-form :model="basicSettings" label-width="120px">
            <el-form-item label="网站名称">
              <el-input v-model="basicSettings.site_name" />
            </el-form-item>
            <el-form-item label="网站描述">
              <el-input v-model="basicSettings.site_description" type="textarea" />
            </el-form-item>
            <el-form-item label="联系邮箱">
              <el-input v-model="basicSettings.contact_email" />
            </el-form-item>
          </el-form>
        </el-tab-pane>
        <el-tab-pane label="安全设置" name="security">
          <el-form :model="securitySettings" label-width="120px">
            <el-form-item label="登录失败次数限制">
              <el-input-number v-model="securitySettings.login_attempts" :min="1" :max="10" />
            </el-form-item>
            <el-form-item label="会话超时时间(分钟)">
              <el-input-number v-model="securitySettings.session_timeout" :min="5" :max="1440" />
            </el-form-item>
          </el-form>
        </el-tab-pane>
      </el-tabs>
      <div class="settings-actions">
        <el-button type="primary" @click="saveSettings">保存设置</el-button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'

const activeTab = ref('basic')
const basicSettings = ref({
  site_name: '',
  site_description: '',
  contact_email: ''
})
const securitySettings = ref({
  login_attempts: 5,
  session_timeout: 30
})

const saveSettings = () => {
  console.log('保存设置')
}

onMounted(() => {
  // 获取设置数据
  console.log('加载系统设置')
})
</script>

<style scoped>
.settings-view {
  padding: 20px;
}

.settings-container {
  margin-top: 20px;
  max-width: 800px;
}

.settings-actions {
  margin-top: 20px;
  text-align: right;
}
</style>
