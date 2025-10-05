<template>
  <div class="member-management">
    <div class="member-list">
      <div 
        v-for="member in members" 
        :key="member.id"
        class="member-item"
      >
        <div class="member-info">
          <el-avatar :src="member.avatar" :size="40">
            {{ member.username?.charAt(0).toUpperCase() }}
          </el-avatar>
          <div class="member-details">
            <div class="member-name">
              {{ member.nickname || member.username }}
              <el-tag 
                v-if="member.status === 'muted'" 
                type="warning" 
                size="small"
              >
                禁言中
              </el-tag>
              <el-tag 
                v-if="member.status === 'banned'" 
                type="danger" 
                size="small"
              >
                已封禁
              </el-tag>
            </div>
            <div class="member-meta">
              <span>加入时间: {{ formatTime(member.joined_at) }}</span>
              <span>消息数: {{ member.message_count }}</span>
              <span v-if="member.is_online" class="online-status">在线</span>
            </div>
          </div>
        </div>
        
        <div class="member-actions">
          <el-dropdown 
            v-if="canManageMember(member)"
            @command="(command) => handleAction(command, member)"
          >
            <el-button size="small" type="text">
              管理 <el-icon><ArrowDown /></el-icon>
            </el-button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item 
                  v-if="member.status === 'active'"
                  command="mute"
                >
                  禁言
                </el-dropdown-item>
                <el-dropdown-item 
                  v-if="member.status === 'muted'"
                  command="unmute"
                >
                  解除禁言
                </el-dropdown-item>
                <el-dropdown-item 
                  v-if="member.status === 'active'"
                  command="ban"
                >
                  封禁
                </el-dropdown-item>
                <el-dropdown-item 
                  v-if="member.status === 'banned'"
                  command="unban"
                >
                  解除封禁
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </div>
    </div>

    <!-- 禁言对话框 -->
    <el-dialog
      v-model="showMuteDialog"
      title="禁言用户"
      width="400px"
    >
      <el-form :model="muteForm" :rules="muteRules" ref="muteFormRef" label-width="80px">
        <el-form-item label="用户">
          <span>{{ muteForm.username }}</span>
        </el-form-item>
        <el-form-item label="禁言时长" prop="duration">
          <el-select v-model="muteForm.duration_type" placeholder="选择禁言类型">
            <el-option label="永久禁言" value="permanent" />
            <el-option label="临时禁言" value="temporary" />
          </el-select>
        </el-form-item>
        <el-form-item 
          v-if="muteForm.duration_type === 'temporary'"
          label="禁言时长" 
          prop="duration_value"
        >
          <el-input-number 
            v-model="muteForm.duration_value" 
            :min="1" 
            :max="365"
            placeholder="天数"
          />
          <span style="margin-left: 8px;">天</span>
        </el-form-item>
        <el-form-item label="禁言原因" prop="reason">
          <el-input 
            v-model="muteForm.reason" 
            type="textarea" 
            :rows="3"
            placeholder="请输入禁言原因"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showMuteDialog = false">取消</el-button>
        <el-button type="primary" @click="confirmMute">确认禁言</el-button>
      </template>
    </el-dialog>

    <!-- 封禁对话框 -->
    <el-dialog
      v-model="showBanDialog"
      title="封禁用户"
      width="400px"
    >
      <el-form :model="banForm" :rules="banRules" ref="banFormRef" label-width="80px">
        <el-form-item label="用户">
          <span>{{ banForm.username }}</span>
        </el-form-item>
        <el-form-item label="封禁时长" prop="duration">
          <el-select v-model="banForm.duration_type" placeholder="选择封禁类型">
            <el-option label="永久封禁" value="permanent" />
            <el-option label="临时封禁" value="temporary" />
          </el-select>
        </el-form-item>
        <el-form-item 
          v-if="banForm.duration_type === 'temporary'"
          label="封禁时长" 
          prop="duration_value"
        >
          <el-input-number 
            v-model="banForm.duration_value" 
            :min="1" 
            :max="365"
            placeholder="天数"
          />
          <span style="margin-left: 8px;">天</span>
        </el-form-item>
        <el-form-item label="封禁原因" prop="reason">
          <el-input 
            v-model="banForm.reason" 
            type="textarea" 
            :rows="3"
            placeholder="请输入封禁原因"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showBanDialog = false">取消</el-button>
        <el-button type="danger" @click="confirmBan">确认封禁</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowDown } from '@element-plus/icons-vue'
import { useChatStore } from '@/stores/chat'
import { useUserStore } from '@/stores/user'
import { formatTime } from '@/utils/date'

// Props
const props = defineProps({
  room: {
    type: Object,
    required: true
  }
})

// Emits
const emit = defineEmits(['mute', 'unmute', 'ban', 'unban'])

// Stores
const chatStore = useChatStore()
const userStore = useUserStore()

// Reactive data
const members = ref([])
const showMuteDialog = ref(false)
const showBanDialog = ref(false)
const muteFormRef = ref(null)
const banFormRef = ref(null)

const muteForm = reactive({
  user_id: null,
  username: '',
  duration_type: 'temporary',
  duration_value: 1,
  reason: ''
})

const banForm = reactive({
  user_id: null,
  username: '',
  duration_type: 'temporary',
  duration_value: 1,
  reason: ''
})

const muteRules = {
  duration_type: [
    { required: true, message: '请选择禁言类型', trigger: 'change' }
  ],
  duration_value: [
    { required: true, message: '请输入禁言时长', trigger: 'blur' },
    { type: 'number', min: 1, max: 365, message: '时长应在 1 到 365 天之间', trigger: 'blur' }
  ],
  reason: [
    { required: true, message: '请输入禁言原因', trigger: 'blur' }
  ]
}

const banRules = {
  duration_type: [
    { required: true, message: '请选择封禁类型', trigger: 'change' }
  ],
  duration_value: [
    { required: true, message: '请输入封禁时长', trigger: 'blur' },
    { type: 'number', min: 1, max: 365, message: '时长应在 1 到 365 天之间', trigger: 'blur' }
  ],
  reason: [
    { required: true, message: '请输入封禁原因', trigger: 'blur' }
  ]
}

// Computed
const currentUser = computed(() => userStore.currentUser)
const isModerator = computed(() => chatStore.isModerator)

// Methods
const loadMembers = async () => {
  try {
    const data = await chatStore.getRoomMembers(props.room.id)
    members.value = data
  } catch (error) {
    ElMessage.error('加载成员列表失败: ' + error.message)
  }
}

const canManageMember = (member) => {
  // 不能管理自己
  if (member.user_id === currentUser.value?.id) {
    return false
  }
  
  // 只有管理员可以管理成员
  if (!isModerator.value) {
    return false
  }
  
  return true
}

const handleAction = (command, member) => {
  switch (command) {
    case 'mute':
      showMuteDialog.value = true
      muteForm.user_id = member.user_id
      muteForm.username = member.nickname || member.username
      muteForm.duration_type = 'temporary'
      muteForm.duration_value = 1
      muteForm.reason = ''
      break
    case 'unmute':
      handleUnmute(member)
      break
    case 'ban':
      showBanDialog.value = true
      banForm.user_id = member.user_id
      banForm.username = member.nickname || member.username
      banForm.duration_type = 'temporary'
      banForm.duration_value = 1
      banForm.reason = ''
      break
    case 'unban':
      handleUnban(member)
      break
  }
}

const confirmMute = async () => {
  try {
    await muteFormRef.value.validate()
    
    const duration = muteForm.duration_type === 'permanent' 
      ? null 
      : new Date(Date.now() + muteForm.duration_value * 24 * 60 * 60 * 1000)
    
    emit('mute', muteForm.user_id, duration, muteForm.reason)
    showMuteDialog.value = false
  } catch (error) {
    if (error !== false) {
      ElMessage.error('禁言失败: ' + error.message)
    }
  }
}

const handleUnmute = async (member) => {
  try {
    await ElMessageBox.confirm(`确定要解除 ${member.nickname || member.username} 的禁言吗？`, '确认解除禁言', {
      type: 'warning'
    })
    
    emit('unmute', member.user_id)
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('解除禁言失败: ' + error.message)
    }
  }
}

const confirmBan = async () => {
  try {
    await banFormRef.value.validate()
    
    const duration = banForm.duration_type === 'permanent' 
      ? null 
      : new Date(Date.now() + banForm.duration_value * 24 * 60 * 60 * 1000)
    
    emit('ban', banForm.user_id, duration, banForm.reason)
    showBanDialog.value = false
  } catch (error) {
    if (error !== false) {
      ElMessage.error('封禁失败: ' + error.message)
    }
  }
}

const handleUnban = async (member) => {
  try {
    await ElMessageBox.confirm(`确定要解除 ${member.nickname || member.username} 的封禁吗？`, '确认解除封禁', {
      type: 'warning'
    })
    
    emit('unban', member.user_id)
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('解除封禁失败: ' + error.message)
    }
  }
}

// Lifecycle
onMounted(() => {
  loadMembers()
})
</script>

<style scoped>
.member-management {
  max-height: 500px;
  overflow-y: auto;
}

.member-list {
  padding: 8px;
}

.member-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px;
  margin-bottom: 8px;
  border-radius: 8px;
  background: #f8f9fa;
  border: 1px solid #e4e7ed;
}

.member-info {
  display: flex;
  align-items: center;
  gap: 12px;
  flex: 1;
}

.member-details {
  flex: 1;
}

.member-name {
  font-weight: 600;
  color: #303133;
  margin-bottom: 4px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.member-meta {
  display: flex;
  gap: 12px;
  font-size: 12px;
  color: #909399;
}

.online-status {
  color: #67c23a;
  font-weight: 500;
}

.member-actions {
  display: flex;
  gap: 8px;
}

/* 滚动条样式 */
.member-management::-webkit-scrollbar {
  width: 6px;
}

.member-management::-webkit-scrollbar-track {
  background: #f1f1f1;
}

.member-management::-webkit-scrollbar-thumb {
  background: #c1c1c1;
  border-radius: 3px;
}

.member-management::-webkit-scrollbar-thumb:hover {
  background: #a8a8a8;
}
</style>
