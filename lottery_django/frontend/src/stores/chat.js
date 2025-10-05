import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { chatApi } from '@/api/chat'

export const useChatStore = defineStore('chat', () => {
  // State
  const chatRooms = ref([])
  const currentRoom = ref(null)
  const messages = ref([])
  const members = ref([])
  const loading = ref(false)
  const error = ref(null)

  // Getters
  const isModerator = computed(() => {
    if (!currentRoom.value || !currentRoom.value.moderators) return false
    return currentRoom.value.moderators.some(mod => mod.user_id === currentUser.value?.id)
  })

  const isMuted = computed(() => {
    if (!currentRoom.value || !members.value) return false
    const member = members.value.find(m => m.user_id === currentUser.value?.id)
    return member?.status === 'muted'
  })

  const currentUser = computed(() => {
    // 这里应该从用户store获取当前用户
    return JSON.parse(localStorage.getItem('user') || '{}')
  })

  // Actions
  const loadChatRooms = async () => {
    try {
      loading.value = true
      error.value = null
      
      const response = await chatApi.getChatRooms()
      chatRooms.value = response.data || []
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  const createRoom = async (roomData) => {
    try {
      loading.value = true
      error.value = null
      
      const response = await chatApi.createRoom(roomData)
      const newRoom = response.data
      
      chatRooms.value.unshift(newRoom)
      return newRoom
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  const loadRoom = async (roomId) => {
    try {
      loading.value = true
      error.value = null
      
      const response = await chatApi.getRoomDetail(roomId)
      currentRoom.value = response.data
      
      return currentRoom.value
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  const joinRoom = async (roomId) => {
    try {
      loading.value = true
      error.value = null
      
      await chatApi.joinRoom(roomId)
      
      // 重新加载聊天室列表
      await loadChatRooms()
      
      // 如果当前房间是加入的房间，重新加载房间信息
      if (currentRoom.value?.id === roomId) {
        await loadRoom(roomId)
      }
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  const leaveRoom = async (roomId) => {
    try {
      loading.value = true
      error.value = null
      
      await chatApi.leaveRoom(roomId)
      
      // 重新加载聊天室列表
      await loadChatRooms()
      
      // 如果离开的是当前房间，清空当前房间
      if (currentRoom.value?.id === roomId) {
        currentRoom.value = null
        messages.value = []
        members.value = []
      }
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  const loadMessages = async (roomId, limit = 50, offset = 0) => {
    try {
      loading.value = true
      error.value = null
      
      const response = await chatApi.getMessages(roomId, { limit, offset })
      const data = response.data
      
      if (offset === 0) {
        messages.value = data.messages || []
      } else {
        messages.value.unshift(...(data.messages || []))
      }
      
      return data
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  const sendMessage = async (roomId, messageData) => {
    try {
      loading.value = true
      error.value = null
      
      const response = await chatApi.sendMessage(roomId, messageData)
      const newMessage = response.data
      
      messages.value.push(newMessage)
      
      return newMessage
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  const addMessage = (message) => {
    // WebSocket接收到的消息
    messages.value.push(message)
  }

  const editMessage = async (messageId, messageData) => {
    try {
      loading.value = true
      error.value = null
      
      const response = await chatApi.editMessage(messageId, messageData)
      const updatedMessage = response.data
      
      const index = messages.value.findIndex(m => m.id === messageId)
      if (index !== -1) {
        messages.value[index] = updatedMessage
      }
      
      return updatedMessage
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  const deleteMessage = async (messageId) => {
    try {
      loading.value = true
      error.value = null
      
      await chatApi.deleteMessage(messageId)
      
      const index = messages.value.findIndex(m => m.id === messageId)
      if (index !== -1) {
        messages.value.splice(index, 1)
      }
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  const getRoomMembers = async (roomId) => {
    try {
      loading.value = true
      error.value = null
      
      const response = await chatApi.getRoomMembers(roomId)
      members.value = response.data || []
      
      return members.value
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  const muteMember = async (roomId, userId, muteData) => {
    try {
      loading.value = true
      error.value = null
      
      await chatApi.muteMember(roomId, userId, muteData)
      
      // 重新加载成员列表
      await getRoomMembers(roomId)
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  const unmuteMember = async (roomId, userId) => {
    try {
      loading.value = true
      error.value = null
      
      await chatApi.unmuteMember(roomId, userId)
      
      // 重新加载成员列表
      await getRoomMembers(roomId)
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  const banMember = async (roomId, userId, banData) => {
    try {
      loading.value = true
      error.value = null
      
      await chatApi.banMember(roomId, userId, banData)
      
      // 重新加载成员列表
      await getRoomMembers(roomId)
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  const unbanMember = async (roomId, userId) => {
    try {
      loading.value = true
      error.value = null
      
      await chatApi.unbanMember(roomId, userId)
      
      // 重新加载成员列表
      await getRoomMembers(roomId)
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  const clearError = () => {
    error.value = null
  }

  const reset = () => {
    chatRooms.value = []
    currentRoom.value = null
    messages.value = []
    members.value = []
    loading.value = false
    error.value = null
  }

  return {
    // State
    chatRooms,
    currentRoom,
    messages,
    members,
    loading,
    error,
    
    // Getters
    isModerator,
    isMuted,
    currentUser,
    
    // Actions
    loadChatRooms,
    createRoom,
    loadRoom,
    joinRoom,
    leaveRoom,
    loadMessages,
    sendMessage,
    addMessage,
    editMessage,
    deleteMessage,
    getRoomMembers,
    muteMember,
    unmuteMember,
    banMember,
    unbanMember,
    clearError,
    reset
  }
})
