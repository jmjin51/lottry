<template>
  <div class="mobile-chat">
    <!-- 聊天室列表 -->
    <div class="chat-rooms">
      <div class="room-item" 
           v-for="room in chatRooms" 
           :key="room.id"
           :class="{ active: selectedRoom?.id === room.id }"
           @click="selectRoom(room)">
        <div class="room-avatar">
          <el-avatar :size="40" :src="room.avatar">
            {{ room.name.charAt(0) }}
          </el-avatar>
          <div v-if="room.unreadCount > 0" class="unread-badge">
            {{ room.unreadCount }}
          </div>
        </div>
        <div class="room-info">
          <div class="room-name">{{ room.name }}</div>
          <div class="room-last-message">{{ room.lastMessage }}</div>
        </div>
        <div class="room-meta">
          <div class="room-time">{{ formatTime(room.lastTime) }}</div>
          <div v-if="room.onlineCount > 0" class="online-count">
            {{ room.onlineCount }}人在线
          </div>
        </div>
      </div>
    </div>

    <!-- 聊天界面 -->
    <div v-if="selectedRoom" class="chat-interface">
      <!-- 聊天头部 -->
      <div class="chat-header">
        <div class="header-info">
          <el-avatar :size="32" :src="selectedRoom.avatar">
            {{ selectedRoom.name.charAt(0) }}
          </el-avatar>
          <div class="room-details">
            <div class="room-name">{{ selectedRoom.name }}</div>
            <div class="room-status">
              {{ selectedRoom.onlineCount }}人在线
            </div>
          </div>
        </div>
        <div class="header-actions">
          <el-icon @click="showRoomInfo = true"><InfoFilled /></el-icon>
        </div>
      </div>

      <!-- 消息列表 -->
      <div class="messages-container" ref="messagesContainer">
        <div v-for="message in messages" :key="message.id" class="message-item">
          <div class="message-avatar">
            <el-avatar :size="32" :src="message.user.avatar">
              {{ message.user.username.charAt(0) }}
            </el-avatar>
          </div>
          <div class="message-content">
            <div class="message-header">
              <span class="username">{{ message.user.username }}</span>
              <span class="message-time">{{ formatTime(message.time) }}</span>
            </div>
            <div class="message-text">{{ message.content }}</div>
          </div>
        </div>
      </div>

      <!-- 消息输入 -->
      <div class="message-input">
        <div class="input-container">
          <el-input
            v-model="newMessage"
            placeholder="输入消息..."
            @keyup.enter="sendMessage"
            :disabled="!selectedRoom">
            <template #append>
              <el-button @click="sendMessage" :disabled="!newMessage.trim()">
                发送
              </el-button>
            </template>
          </el-input>
        </div>
      </div>
    </div>

    <!-- 聊天室信息弹窗 -->
    <el-dialog
      v-model="showRoomInfo"
      title="聊天室信息"
      width="90%"
      class="mobile-dialog">
      <div class="room-info-content">
        <div class="info-section">
          <h4>基本信息</h4>
          <div class="info-item">
            <span>房间名称:</span>
            <span>{{ selectedRoom?.name }}</span>
          </div>
          <div class="info-item">
            <span>在线人数:</span>
            <span>{{ selectedRoom?.onlineCount }}人</span>
          </div>
          <div class="info-item">
            <span>房间类型:</span>
            <span>{{ selectedRoom?.type }}</span>
          </div>
        </div>
        
        <div class="info-section">
          <h4>在线成员</h4>
          <div class="members-list">
            <div v-for="member in onlineMembers" :key="member.id" class="member-item">
              <el-avatar :size="32" :src="member.avatar">
                {{ member.username.charAt(0) }}
              </el-avatar>
              <span class="member-name">{{ member.username }}</span>
              <el-tag size="small" type="success">在线</el-tag>
            </div>
          </div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick, watch } from 'vue'
import { InfoFilled } from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'
import { ElMessage } from 'element-plus'

const userStore = useUserStore()

// 响应式数据
const selectedRoom = ref(null)
const showRoomInfo = ref(false)
const newMessage = ref('')
const messagesContainer = ref(null)

// 聊天室数据
const chatRooms = ref([
  {
    id: 1,
    name: '双色球讨论',
    avatar: '',
    type: '彩票讨论',
    lastMessage: '今天开奖号码预测',
    lastTime: new Date().toISOString(),
    unreadCount: 3,
    onlineCount: 25
  },
  {
    id: 2,
    name: '大乐透分析',
    avatar: '',
    type: '彩票分析',
    lastMessage: '专家推荐号码',
    lastTime: new Date(Date.now() - 3600000).toISOString(),
    unreadCount: 0,
    onlineCount: 18
  },
  {
    id: 3,
    name: '投注技巧',
    avatar: '',
    type: '技巧分享',
    lastMessage: '如何提高中奖率',
    lastTime: new Date(Date.now() - 7200000).toISOString(),
    unreadCount: 1,
    onlineCount: 32
  }
])

// 消息数据
const messages = ref([
  {
    id: 1,
    user: {
      id: 1,
      username: '张三',
      avatar: ''
    },
    content: '大家好，今天双色球有什么推荐吗？',
    time: new Date(Date.now() - 1800000).toISOString()
  },
  {
    id: 2,
    user: {
      id: 2,
      username: '李四',
      avatar: ''
    },
    content: '我推荐红球：03, 12, 18, 25, 31, 33',
    time: new Date(Date.now() - 1200000).toISOString()
  },
  {
    id: 3,
    user: {
      id: 3,
      username: '王五',
      avatar: ''
    },
    content: '蓝球建议选择 08 或 16',
    time: new Date(Date.now() - 600000).toISOString()
  }
])

// 在线成员
const onlineMembers = ref([
  { id: 1, username: '张三', avatar: '' },
  { id: 2, username: '李四', avatar: '' },
  { id: 3, username: '王五', avatar: '' },
  { id: 4, username: '赵六', avatar: '' }
])

// 方法
const selectRoom = (room) => {
  selectedRoom.value = room
  // 清空未读消息
  room.unreadCount = 0
  // 滚动到底部
  nextTick(() => {
    scrollToBottom()
  })
}

const sendMessage = () => {
  if (!newMessage.value.trim() || !selectedRoom.value) return
  
  const message = {
    id: Date.now(),
    user: {
      id: userStore.user?.id || 1,
      username: userStore.user?.username || '我',
      avatar: userStore.user?.avatar || ''
    },
    content: newMessage.value,
    time: new Date().toISOString()
  }
  
  messages.value.push(message)
  newMessage.value = ''
  
  // 滚动到底部
  nextTick(() => {
    scrollToBottom()
  })
  
  ElMessage.success('消息发送成功')
}

const scrollToBottom = () => {
  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
  }
}

const formatTime = (time) => {
  const date = new Date(time)
  const now = new Date()
  const diff = now - date
  
  if (diff < 60000) { // 1分钟内
    return '刚刚'
  } else if (diff < 3600000) { // 1小时内
    return `${Math.floor(diff / 60000)}分钟前`
  } else if (diff < 86400000) { // 24小时内
    return `${Math.floor(diff / 3600000)}小时前`
  } else {
    return date.toLocaleDateString()
  }
}

// 监听器
watch(selectedRoom, (newRoom) => {
  if (newRoom) {
    // 加载该房间的消息
    loadRoomMessages(newRoom.id)
  }
})

// 方法
const loadRoomMessages = async (roomId) => {
  try {
    // 这里应该调用API加载消息
    // 暂时使用模拟数据
    console.log(`加载房间 ${roomId} 的消息`)
  } catch (error) {
    console.error('加载消息失败:', error)
  }
}

// 生命周期
onMounted(() => {
  // 初始化用户信息
  userStore.init()
})
</script>

<style scoped>
.mobile-chat {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background-color: #f5f5f5;
}

.chat-rooms {
  background: white;
  border-bottom: 1px solid #e0e0e0;
  max-height: 200px;
  overflow-y: auto;
}

.room-item {
  display: flex;
  align-items: center;
  padding: 12px 16px;
  cursor: pointer;
  transition: background-color 0.3s;
  border-bottom: 1px solid #f0f0f0;
}

.room-item:hover {
  background-color: #f8f9fa;
}

.room-item.active {
  background-color: #f0f4ff;
  border-left: 3px solid #667eea;
}

.room-avatar {
  position: relative;
  margin-right: 12px;
}

.unread-badge {
  position: absolute;
  top: -4px;
  right: -4px;
  background: #ff4757;
  color: white;
  border-radius: 50%;
  width: 18px;
  height: 18px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 10px;
  font-weight: 600;
}

.room-info {
  flex: 1;
  min-width: 0;
}

.room-name {
  font-weight: 600;
  color: #333;
  margin-bottom: 4px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.room-last-message {
  font-size: 12px;
  color: #666;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.room-meta {
  text-align: right;
  font-size: 12px;
  color: #999;
}

.room-time {
  margin-bottom: 4px;
}

.online-count {
  color: #667eea;
  font-weight: 500;
}

.chat-interface {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: white;
}

.chat-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  border-bottom: 1px solid #e0e0e0;
  background: white;
}

.header-info {
  display: flex;
  align-items: center;
  gap: 12px;
}

.room-details {
  flex: 1;
}

.room-name {
  font-weight: 600;
  color: #333;
  margin-bottom: 2px;
}

.room-status {
  font-size: 12px;
  color: #667eea;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

.header-actions .el-icon {
  font-size: 18px;
  color: #666;
  cursor: pointer;
  padding: 4px;
  border-radius: 4px;
  transition: background-color 0.3s;
}

.header-actions .el-icon:hover {
  background-color: #f0f0f0;
}

.messages-container {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
  background: #f8f9fa;
}

.message-item {
  display: flex;
  margin-bottom: 16px;
  gap: 12px;
}

.message-avatar {
  flex-shrink: 0;
}

.message-content {
  flex: 1;
  min-width: 0;
}

.message-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.username {
  font-weight: 600;
  color: #333;
  font-size: 14px;
}

.message-time {
  font-size: 12px;
  color: #999;
}

.message-text {
  background: white;
  padding: 8px 12px;
  border-radius: 12px;
  font-size: 14px;
  line-height: 1.4;
  color: #333;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);
}

.message-input {
  padding: 12px 16px;
  border-top: 1px solid #e0e0e0;
  background: white;
}

.input-container {
  display: flex;
  gap: 8px;
}

.message-input .el-input {
  flex: 1;
}

/* 聊天室信息弹窗样式 */
.room-info-content {
  padding: 16px 0;
}

.info-section {
  margin-bottom: 24px;
}

.info-section:last-child {
  margin-bottom: 0;
}

.info-section h4 {
  margin: 0 0 12px 0;
  font-size: 16px;
  color: #333;
}

.info-item {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
  font-size: 14px;
}

.info-item:last-child {
  margin-bottom: 0;
}

.members-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.member-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px;
  background: #f8f9fa;
  border-radius: 8px;
}

.member-name {
  flex: 1;
  font-size: 14px;
  color: #333;
}

/* 响应式设计 */
@media (max-width: 480px) {
  .room-item {
    padding: 10px 12px;
  }
  
  .room-name {
    font-size: 14px;
  }
  
  .room-last-message {
    font-size: 11px;
  }
  
  .messages-container {
    padding: 12px;
  }
  
  .message-item {
    margin-bottom: 12px;
  }
  
  .message-text {
    font-size: 13px;
    padding: 6px 10px;
  }
}
</style>
