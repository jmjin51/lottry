<template>
  <div class="chat-room-list">
    <div class="list-header">
      <h3>聊天室列表</h3>
      <el-button 
        type="primary" 
        size="small"
        @click="showCreateDialog = true"
        v-if="isAdmin"
      >
        创建聊天室
      </el-button>
    </div>

    <div class="room-list">
      <div 
        v-for="room in chatRooms" 
        :key="room.id"
        class="room-item"
        :class="{ active: currentRoomId === room.id }"
        @click="selectRoom(room)"
      >
        <div class="room-info">
          <div class="room-name">{{ room.name }}</div>
          <div class="room-description">{{ room.description }}</div>
          <div class="room-meta">
            <span class="room-type">{{ getRoomTypeText(room.room_type) }}</span>
            <span class="member-count">{{ room.member_count }} 人</span>
            <span class="message-count">{{ room.message_count }} 条消息</span>
          </div>
        </div>
        <div class="room-status">
          <el-tag 
            :type="getStatusType(room.status)" 
            size="small"
          >
            {{ getStatusText(room.status) }}
          </el-tag>
          <div v-if="room.is_moderator" class="moderator-badge">
            <el-icon><Star /></el-icon>
          </div>
        </div>
      </div>
    </div>

    <!-- 创建聊天室对话框 -->
    <el-dialog
      v-model="showCreateDialog"
      title="创建聊天室"
      width="500px"
    >
      <el-form :model="newRoom" :rules="roomRules" ref="roomForm" label-width="100px">
        <el-form-item label="聊天室名称" prop="name">
          <el-input v-model="newRoom.name" placeholder="请输入聊天室名称" />
        </el-form-item>
        <el-form-item label="聊天室描述" prop="description">
          <el-input 
            v-model="newRoom.description" 
            type="textarea" 
            :rows="3"
            placeholder="请输入聊天室描述"
          />
        </el-form-item>
        <el-form-item label="聊天室类型" prop="room_type">
          <el-select v-model="newRoom.room_type" placeholder="请选择聊天室类型">
            <el-option label="公开聊天室" value="public" />
            <el-option label="私密聊天室" value="private" />
            <el-option label="系统通知" value="system" />
            <el-option label="客服支持" value="support" />
          </el-select>
        </el-form-item>
        <el-form-item label="最大成员数" prop="max_members">
          <el-input-number 
            v-model="newRoom.max_members" 
            :min="10" 
            :max="10000"
            placeholder="最大成员数"
          />
        </el-form-item>
        <el-form-item label="权限设置">
          <el-checkbox v-model="newRoom.allow_guest">允许游客访问</el-checkbox>
          <el-checkbox v-model="newRoom.require_approval">需要审批加入</el-checkbox>
        </el-form-item>
        <el-form-item label="功能设置">
          <el-checkbox v-model="newRoom.allow_file_upload">允许文件上传</el-checkbox>
          <el-checkbox v-model="newRoom.allow_image_upload">允许图片上传</el-checkbox>
          <el-checkbox v-model="newRoom.allow_emoji">允许表情</el-checkbox>
          <el-checkbox v-model="newRoom.allow_mention">允许@提及</el-checkbox>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" @click="createRoom" :loading="creating">
          创建
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Star } from '@element-plus/icons-vue'
import { useChatStore } from '@/stores/chat'
import { useUserStore } from '@/stores/user'

// Props
const props = defineProps({
  currentRoomId: {
    type: Number,
    default: null
  }
})

// Emits
const emit = defineEmits(['room-selected'])

// Stores
const chatStore = useChatStore()
const userStore = useUserStore()

// Reactive data
const showCreateDialog = ref(false)
const creating = ref(false)
const roomForm = ref(null)

const newRoom = reactive({
  name: '',
  description: '',
  room_type: 'public',
  max_members: 1000,
  allow_guest: false,
  require_approval: false,
  allow_file_upload: true,
  allow_image_upload: true,
  allow_emoji: true,
  allow_mention: true
})

const roomRules = {
  name: [
    { required: true, message: '请输入聊天室名称', trigger: 'blur' },
    { min: 2, max: 100, message: '名称长度在 2 到 100 个字符', trigger: 'blur' }
  ],
  description: [
    { max: 500, message: '描述不能超过 500 个字符', trigger: 'blur' }
  ],
  room_type: [
    { required: true, message: '请选择聊天室类型', trigger: 'change' }
  ],
  max_members: [
    { required: true, message: '请输入最大成员数', trigger: 'blur' },
    { type: 'number', min: 10, max: 10000, message: '成员数应在 10 到 10000 之间', trigger: 'blur' }
  ]
}

// Computed
const chatRooms = computed(() => chatStore.chatRooms)
const isAdmin = computed(() => userStore.isAdmin)

// Methods
const selectRoom = (room) => {
  emit('room-selected', room)
}

const createRoom = async () => {
  try {
    await roomForm.value.validate()
    creating.value = true
    
    await chatStore.createRoom(newRoom)
    
    ElMessage.success('聊天室创建成功')
    showCreateDialog.value = false
    
    // 重置表单
    Object.assign(newRoom, {
      name: '',
      description: '',
      room_type: 'public',
      max_members: 1000,
      allow_guest: false,
      require_approval: false,
      allow_file_upload: true,
      allow_image_upload: true,
      allow_emoji: true,
      allow_mention: true
    })
  } catch (error) {
    if (error !== false) { // 表单验证失败时 error 为 false
      ElMessage.error('创建聊天室失败: ' + error.message)
    }
  } finally {
    creating.value = false
  }
}

const getRoomTypeText = (type) => {
  const typeMap = {
    'public': '公开',
    'private': '私密',
    'system': '系统',
    'support': '客服'
  }
  return typeMap[type] || type
}

const getStatusText = (status) => {
  const statusMap = {
    'active': '活跃',
    'inactive': '非活跃',
    'archived': '已归档',
    'banned': '已封禁'
  }
  return statusMap[status] || status
}

const getStatusType = (status) => {
  const typeMap = {
    'active': 'success',
    'inactive': 'info',
    'archived': 'warning',
    'banned': 'danger'
  }
  return typeMap[status] || 'info'
}

// Lifecycle
onMounted(async () => {
  try {
    await chatStore.loadChatRooms()
  } catch (error) {
    ElMessage.error('加载聊天室列表失败: ' + error.message)
  }
})
</script>

<style scoped>
.chat-room-list {
  height: 100vh;
  background: #fff;
  border-right: 1px solid #e4e7ed;
}

.list-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  border-bottom: 1px solid #e4e7ed;
  background: #f8f9fa;
}

.list-header h3 {
  margin: 0;
  color: #303133;
}

.room-list {
  padding: 8px;
  overflow-y: auto;
  height: calc(100vh - 60px);
}

.room-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  margin-bottom: 4px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  border: 1px solid transparent;
}

.room-item:hover {
  background: #f5f7fa;
  border-color: #e4e7ed;
}

.room-item.active {
  background: #e3f2fd;
  border-color: #409eff;
}

.room-info {
  flex: 1;
}

.room-name {
  font-weight: 600;
  color: #303133;
  margin-bottom: 4px;
}

.room-description {
  color: #606266;
  font-size: 14px;
  margin-bottom: 4px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.room-meta {
  display: flex;
  gap: 12px;
  font-size: 12px;
  color: #909399;
}

.room-status {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 4px;
}

.moderator-badge {
  color: #f56c6c;
  font-size: 16px;
}

/* 滚动条样式 */
.room-list::-webkit-scrollbar {
  width: 6px;
}

.room-list::-webkit-scrollbar-track {
  background: #f1f1f1;
}

.room-list::-webkit-scrollbar-thumb {
  background: #c1c1c1;
  border-radius: 3px;
}

.room-list::-webkit-scrollbar-thumb:hover {
  background: #a8a8a8;
}

/* 表单样式 */
.el-form-item {
  margin-bottom: 16px;
}

.el-checkbox {
  margin-right: 16px;
  margin-bottom: 8px;
}
</style>
