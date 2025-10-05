import request from '@/utils/request'

// 聊天室API接口
export const chatApi = {
  // 获取聊天室列表
  getChatRooms() {
    return request({
      url: '/api/chat/rooms/',
      method: 'get'
    })
  },

  // 创建聊天室
  createRoom(data) {
    return request({
      url: '/api/chat/rooms/create/',
      method: 'post',
      data
    })
  },

  // 获取聊天室详情
  getRoomDetail(roomId) {
    return request({
      url: `/api/chat/rooms/${roomId}/`,
      method: 'get'
    })
  },

  // 加入聊天室
  joinRoom(roomId) {
    return request({
      url: `/api/chat/rooms/${roomId}/join/`,
      method: 'post'
    })
  },

  // 离开聊天室
  leaveRoom(roomId) {
    return request({
      url: `/api/chat/rooms/${roomId}/leave/`,
      method: 'post'
    })
  },

  // 获取聊天室消息
  getMessages(roomId, params = {}) {
    return request({
      url: `/api/chat/rooms/${roomId}/messages/`,
      method: 'get',
      params
    })
  },

  // 发送消息
  sendMessage(roomId, data) {
    return request({
      url: `/api/chat/rooms/${roomId}/send/`,
      method: 'post',
      data
    })
  },

  // 编辑消息
  editMessage(messageId, data) {
    return request({
      url: `/api/chat/messages/${messageId}/edit/`,
      method: 'post',
      data
    })
  },

  // 删除消息
  deleteMessage(messageId) {
    return request({
      url: `/api/chat/messages/${messageId}/delete/`,
      method: 'post'
    })
  },

  // 获取聊天室成员
  getRoomMembers(roomId) {
    return request({
      url: `/api/chat/rooms/${roomId}/members/`,
      method: 'get'
    })
  },

  // 禁言成员
  muteMember(roomId, userId, data) {
    return request({
      url: `/api/chat/rooms/${roomId}/members/${userId}/mute/`,
      method: 'post',
      data
    })
  },

  // 解除禁言
  unmuteMember(roomId, userId) {
    return request({
      url: `/api/chat/rooms/${roomId}/members/${userId}/unmute/`,
      method: 'post'
    })
  },

  // 封禁成员
  banMember(roomId, userId, data) {
    return request({
      url: `/api/chat/rooms/${roomId}/members/${userId}/ban/`,
      method: 'post',
      data
    })
  },

  // 解除封禁
  unbanMember(roomId, userId) {
    return request({
      url: `/api/chat/rooms/${roomId}/members/${userId}/unban/`,
      method: 'post'
    })
  }
}

// WebSocket连接管理
export class ChatWebSocket {
  constructor(roomId) {
    this.roomId = roomId
    this.ws = null
    this.reconnectAttempts = 0
    this.maxReconnectAttempts = 5
    this.reconnectInterval = 3000
    this.heartbeatInterval = null
    this.messageHandlers = new Map()
  }

  connect() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const wsUrl = `${protocol}//${window.location.host}/ws/chat/${this.roomId}/`
    
    this.ws = new WebSocket(wsUrl)
    
    this.ws.onopen = () => {
      console.log('WebSocket连接已建立')
      this.reconnectAttempts = 0
      this.startHeartbeat()
      this.emit('connected')
    }
    
    this.ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        this.handleMessage(data)
      } catch (error) {
        console.error('解析WebSocket消息失败:', error)
      }
    }
    
    this.ws.onclose = (event) => {
      console.log('WebSocket连接已关闭:', event.code, event.reason)
      this.stopHeartbeat()
      this.emit('disconnected', event)
      
      // 如果不是主动关闭，尝试重连
      if (event.code !== 1000 && this.reconnectAttempts < this.maxReconnectAttempts) {
        this.reconnect()
      }
    }
    
    this.ws.onerror = (error) => {
      console.error('WebSocket错误:', error)
      this.emit('error', error)
    }
  }

  disconnect() {
    if (this.ws) {
      this.ws.close(1000, '主动断开连接')
      this.ws = null
    }
    this.stopHeartbeat()
  }

  reconnect() {
    this.reconnectAttempts++
    console.log(`尝试重连 (${this.reconnectAttempts}/${this.maxReconnectAttempts})`)
    
    setTimeout(() => {
      this.connect()
    }, this.reconnectInterval)
  }

  startHeartbeat() {
    this.heartbeatInterval = setInterval(() => {
      if (this.ws && this.ws.readyState === WebSocket.OPEN) {
        this.send({
          type: 'ping',
          timestamp: Date.now()
        })
      }
    }, 30000) // 30秒心跳
  }

  stopHeartbeat() {
    if (this.heartbeatInterval) {
      clearInterval(this.heartbeatInterval)
      this.heartbeatInterval = null
    }
  }

  send(data) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(data))
    } else {
      console.warn('WebSocket未连接，无法发送消息')
    }
  }

  sendMessage(content, messageType = 'text', replyTo = null) {
    this.send({
      type: 'chat_message',
      content,
      message_type: messageType,
      reply_to: replyTo
    })
  }

  sendTyping(isTyping) {
    this.send({
      type: 'typing',
      is_typing: isTyping
    })
  }

  handleMessage(data) {
    switch (data.type) {
      case 'pong':
        // 心跳响应
        break
      case 'chat_message':
        this.emit('message', data)
        break
      case 'typing':
        this.emit('typing', data)
        break
      case 'system_message':
        this.emit('systemMessage', data)
        break
      case 'error':
        this.emit('error', data)
        break
      default:
        this.emit('message', data)
    }
  }

  on(event, handler) {
    if (!this.messageHandlers.has(event)) {
      this.messageHandlers.set(event, [])
    }
    this.messageHandlers.get(event).push(handler)
  }

  off(event, handler) {
    if (this.messageHandlers.has(event)) {
      const handlers = this.messageHandlers.get(event)
      const index = handlers.indexOf(handler)
      if (index > -1) {
        handlers.splice(index, 1)
      }
    }
  }

  emit(event, data) {
    if (this.messageHandlers.has(event)) {
      this.messageHandlers.get(event).forEach(handler => {
        try {
          handler(data)
        } catch (error) {
          console.error('事件处理器执行失败:', error)
        }
      })
    }
  }
}

export default chatApi
