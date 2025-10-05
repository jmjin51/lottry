<template>
  <div class="chat-room">
    <!-- 聊天室头部 -->
    <div class="chat-header">
      <div class="room-info">
        <h3>{{ currentRoom?.name || '请选择聊天室' }}</h3>
        <span class="member-count">成员: {{ currentRoom?.member_count || 0 }}</span>
      </div>
      <div class="room-actions">
        <el-button 
          v-if="currentRoom && isModerator" 
          type="primary" 
          size="small"
          @click="showMemberManagement = true"
        >
          成员管理
        </el-button>
        <el-button 
          v-if="currentRoom" 
          type="danger" 
          size="small"
          @click="leaveRoom"
        >
          离开聊天室
        </el-button>
      </div>
    </div>

    <!-- 消息列表 -->
    <div class="messages-container" ref="messagesContainer">
      <div 
        v-for="message in messages" 
        :key="message.id"
        class="message-item"
        :class="{
          'system-message': message.message_type === 'system',
          'own-message': message.sender_id === currentUser?.id
        }"
      >
        <div class="message-header">
          <span class="sender-name">{{ message.sender_username || '系统' }}</span>
          <span class="message-time">{{ formatTime(message.created_at) }}</span>
        </div>
        <div class="message-content">
          <div v-if="message.reply_to" class="reply-content">
            <span class="reply-label">回复 {{ message.reply_to_sender }}:</span>
            <span class="reply-text">{{ message.reply_to_content }}</span>
          </div>
          <div class="main-content">{{ message.content }}</div>
          <div v-if="message.is_edited" class="edited-label">(已编辑)</div>
        </div>
        <div class="message-actions">
          <el-button 
            v-if="message.can_reply" 
            size="mini" 
            type="text"
            @click="replyToMessage(message)"
          >
            回复
          </el-button>
          <el-button 
            v-if="message.can_edit" 
            size="mini" 
            type="text"
            @click="editMessage(message)"
          >
            编辑
          </el-button>
          <el-button 
            v-if="message.can_delete" 
            size="mini" 
            type="text"
            @click="deleteMessage(message)"
          >
            删除
          </el-button>
        </div>
      </div>
      
      <!-- 正在输入指示器 -->
      <div v-if="typingUsers.length > 0" class="typing-indicator">
        <span>{{ typingUsers.join(', ') }} 正在输入...</span>
      </div>
    </div>

    <!-- 消息输入区域 -->
    <div class="message-input">
      <div v-if="replyTo" class="reply-preview">
        <span>回复 {{ replyTo.sender_username }}: {{ replyTo.content }}</span>
        <el-button size="mini" type="text" @click="cancelReply">取消</el-button>
      </div>
      <div class="input-group">
        <el-input
          v-model="newMessage"
          type="textarea"
          :rows="2"
          placeholder="输入消息..."
          @keydown.enter.prevent="sendMessage"
          :disabled="isMuted"
        />
        <el-button 
          type="primary" 
          @click="sendMessage"
          :disabled="!newMessage.trim() || isMuted"
        >
          发送
        </el-button>
      </div>
    </div>

    <!-- 成员管理对话框 -->
    <el-dialog
      v-model="showMemberManagement"
      title="成员管理"
      width="600px"
    >
      <MemberManagement 
        :room="currentRoom"
        @mute="handleMute"
        @unmute="handleUnmute"
      />
    </el-dialog>

    <!-- 编辑消息对话框 -->
    <el-dialog
      v-model="showEditDialog"
      title="编辑消息"
      width="400px"
    >
      <el-input
        v-model="editingMessage.content"
        type="textarea"
        :rows="3"
        placeholder="输入消息内容..."
      />
      <template #footer>
        <el-button @click="showEditDialog = false">取消</el-button>
        <el-button type="primary" @click="saveEdit">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onUnmounted, nextTick, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useChatStore } from '@/stores/chat'
import { useUserStore } from '@/stores/user'
import MemberManagement from './MemberManagement.vue'
import { formatTime } from '@/utils/date'

// Props
const props = defineProps({
  roomId: {
    type: Number,
    required: true
  }
})

// Stores
const chatStore = useChatStore()
const userStore = useUserStore()

// Reactive data
const messagesContainer = ref(null)
const newMessage = ref('')
const replyTo = ref(null)
const showMemberManagement = ref(false)
const showEditDialog = ref(false)
const editingMessage = ref({})
const typingUsers = ref([])
const typingTimer = ref(null)

// Computed
const currentRoom = computed(() => chatStore.currentRoom)
const messages = computed(() => chatStore.messages)
const currentUser = computed(() => userStore.currentUser)
const isModerator = computed(() => chatStore.isModerator)
const isMuted = computed(() => chatStore.isMuted)

// WebSocket connection
let ws = null

// Methods
const connectWebSocket = () => {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  const wsUrl = `${protocol}//${window.location.host}/ws/chat/${props.roomId}/`
  
  ws = new WebSocket(wsUrl)
  
  ws.onopen = () => {
    console.log('WebSocket连接已建立')
  }
  
  ws.onmessage = (event) => {
    const data = JSON.parse(event.data)
    handleWebSocketMessage(data)
  }
  
  ws.onclose = () => {
    console.log('WebSocket连接已关闭')
    // 尝试重连
    setTimeout(connectWebSocket, 3000)
  }
  
  ws.onerror = (error) => {
    console.error('WebSocket错误:', error)
  }
}

const handleWebSocketMessage = (data) => {
  switch (data.type) {
    case 'chat_message':
      chatStore.addMessage(data)
      scrollToBottom()
      break
    case 'typing':
      handleTyping(data)
      break
    case 'system_message':
      ElMessage.info(data.message)
      break
    case 'error':
      ElMessage.error(data.message)
      break
  }
}

const handleTyping = (data) => {
  if (data.is_typing) {
    if (!typingUsers.value.includes(data.user)) {
      typingUsers.value.push(data.user)
    }
  } else {
    const index = typingUsers.value.indexOf(data.user)
    if (index > -1) {
      typingUsers.value.splice(index, 1)
    }
  }
}

const sendMessage = async () => {
  if (!newMessage.value.trim()) return
  
  try {
    const messageData = {
      content: newMessage.value.trim(),
      message_type: 'text',
      reply_to: replyTo.value?.id
    }
    
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({
        type: 'chat_message',
        ...messageData
      }))
    } else {
      // 如果WebSocket未连接，使用API发送
      await chatStore.sendMessage(props.roomId, messageData)
    }
    
    newMessage.value = ''
    replyTo.value = null
    
    // 停止正在输入状态
    stopTyping()
  } catch (error) {
    ElMessage.error('发送消息失败: ' + error.message)
  }
}

const replyToMessage = (message) => {
  replyTo.value = message
}

const cancelReply = () => {
  replyTo.value = null
}

const editMessage = (message) => {
  editingMessage.value = { ...message }
  showEditDialog.value = true
}

const saveEdit = async () => {
  try {
    await chatStore.editMessage(editingMessage.value.id, {
      content: editingMessage.value.content
    })
    showEditDialog.value = false
    ElMessage.success('消息编辑成功')
  } catch (error) {
    ElMessage.error('编辑消息失败: ' + error.message)
  }
}

const deleteMessage = async (message) => {
  try {
    await ElMessageBox.confirm('确定要删除这条消息吗？', '确认删除', {
      type: 'warning'
    })
    
    await chatStore.deleteMessage(message.id)
    ElMessage.success('消息删除成功')
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除消息失败: ' + error.message)
    }
  }
}

const leaveRoom = async () => {
  try {
    await ElMessageBox.confirm('确定要离开这个聊天室吗？', '确认离开', {
      type: 'warning'
    })
    
    await chatStore.leaveRoom(props.roomId)
    ElMessage.success('已离开聊天室')
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('离开聊天室失败: ' + error.message)
    }
  }
}

const handleMute = async (userId, duration, reason) => {
  try {
    await chatStore.muteMember(props.roomId, userId, { duration, reason })
    ElMessage.success('禁言成功')
  } catch (error) {
    ElMessage.error('禁言失败: ' + error.message)
  }
}

const handleUnmute = async (userId) => {
  try {
    await chatStore.unmuteMember(props.roomId, userId)
    ElMessage.success('解除禁言成功')
  } catch (error) {
    ElMessage.error('解除禁言失败: ' + error.message)
  }
}

const scrollToBottom = () => {
  nextTick(() => {
    if (messagesContainer.value) {
      messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
    }
  })
}

const startTyping = () => {
  if (ws && ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify({
      type: 'typing',
      is_typing: true
    }))
    
    clearTimeout(typingTimer.value)
    typingTimer.value = setTimeout(stopTyping, 3000)
  }
}

const stopTyping = () => {
  if (ws && ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify({
      type: 'typing',
      is_typing: false
    }))
  }
  clearTimeout(typingTimer.value)
}

// Lifecycle
onMounted(async () => {
  try {
    await chatStore.loadRoom(props.roomId)
    await chatStore.loadMessages(props.roomId)
    connectWebSocket()
  } catch (error) {
    ElMessage.error('加载聊天室失败: ' + error.message)
  }
})

onUnmounted(() => {
  if (ws) {
    ws.close()
  }
  clearTimeout(typingTimer.value)
})

// Watch for new message input
watch(newMessage, () => {
  if (newMessage.value) {
    startTyping()
  }
})
</script>

<style scoped>
.chat-room {
  display: flex;
  flex-direction: column;
  height: 100vh;
  background: #fff;
}

.chat-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  border-bottom: 1px solid #e4e7ed;
  background: #f8f9fa;
}

.room-info h3 {
  margin: 0;
  color: #303133;
}

.member-count {
  color: #909399;
  font-size: 14px;
}

.room-actions {
  display: flex;
  gap: 8px;
}

.messages-container {
  flex: 1;
  padding: 16px;
  overflow-y: auto;
  background: #fafafa;
}

.message-item {
  margin-bottom: 16px;
  padding: 12px;
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

.message-item.own-message {
  background: #e3f2fd;
  margin-left: 20%;
}

.message-item.system-message {
  background: #fff3e0;
  border-left: 4px solid #ff9800;
}

.message-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
}

.sender-name {
  font-weight: 600;
  color: #303133;
}

.message-time {
  color: #909399;
  font-size: 12px;
}

.message-content {
  margin-bottom: 8px;
}

.reply-content {
  background: #f5f5f5;
  padding: 8px;
  border-radius: 4px;
  margin-bottom: 8px;
  border-left: 3px solid #409eff;
}

.reply-label {
  font-size: 12px;
  color: #909399;
}

.reply-text {
  display: block;
  margin-top: 4px;
  color: #606266;
}

.main-content {
  color: #303133;
  line-height: 1.5;
}

.edited-label {
  font-size: 12px;
  color: #909399;
  font-style: italic;
}

.message-actions {
  display: flex;
  gap: 8px;
}

.typing-indicator {
  padding: 8px 12px;
  color: #909399;
  font-style: italic;
  font-size: 14px;
}

.message-input {
  padding: 16px 20px;
  border-top: 1px solid #e4e7ed;
  background: #fff;
}

.reply-preview {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 12px;
  background: #f0f9ff;
  border-radius: 4px;
  margin-bottom: 8px;
  font-size: 14px;
  color: #606266;
}

.input-group {
  display: flex;
  gap: 8px;
  align-items: flex-end;
}

.input-group .el-textarea {
  flex: 1;
}

/* 滚动条样式 */
.messages-container::-webkit-scrollbar {
  width: 6px;
}

.messages-container::-webkit-scrollbar-track {
  background: #f1f1f1;
}

.messages-container::-webkit-scrollbar-thumb {
  background: #c1c1c1;
  border-radius: 3px;
}

.messages-container::-webkit-scrollbar-thumb:hover {
  background: #a8a8a8;
}
</style>
