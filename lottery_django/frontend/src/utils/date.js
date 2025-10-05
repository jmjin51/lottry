/**
 * 日期时间工具函数
 */

/**
 * 格式化时间
 * @param {string|Date} time 时间
 * @param {string} format 格式
 * @returns {string} 格式化后的时间字符串
 */
export function formatTime(time, format = 'YYYY-MM-DD HH:mm:ss') {
  if (!time) return ''
  
  const date = new Date(time)
  if (isNaN(date.getTime())) return ''
  
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  const hours = String(date.getHours()).padStart(2, '0')
  const minutes = String(date.getMinutes()).padStart(2, '0')
  const seconds = String(date.getSeconds()).padStart(2, '0')
  
  return format
    .replace('YYYY', year)
    .replace('MM', month)
    .replace('DD', day)
    .replace('HH', hours)
    .replace('mm', minutes)
    .replace('ss', seconds)
}

/**
 * 格式化相对时间
 * @param {string|Date} time 时间
 * @returns {string} 相对时间字符串
 */
export function formatRelativeTime(time) {
  if (!time) return ''
  
  const date = new Date(time)
  if (isNaN(date.getTime())) return ''
  
  const now = new Date()
  const diff = now - date
  
  const minute = 60 * 1000
  const hour = 60 * minute
  const day = 24 * hour
  const week = 7 * day
  const month = 30 * day
  const year = 365 * day
  
  if (diff < minute) {
    return '刚刚'
  } else if (diff < hour) {
    return `${Math.floor(diff / minute)}分钟前`
  } else if (diff < day) {
    return `${Math.floor(diff / hour)}小时前`
  } else if (diff < week) {
    return `${Math.floor(diff / day)}天前`
  } else if (diff < month) {
    return `${Math.floor(diff / week)}周前`
  } else if (diff < year) {
    return `${Math.floor(diff / month)}个月前`
  } else {
    return `${Math.floor(diff / year)}年前`
  }
}

/**
 * 格式化聊天时间
 * @param {string|Date} time 时间
 * @returns {string} 聊天时间字符串
 */
export function formatChatTime(time) {
  if (!time) return ''
  
  const date = new Date(time)
  if (isNaN(date.getTime())) return ''
  
  const now = new Date()
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate())
  const yesterday = new Date(today.getTime() - 24 * 60 * 60 * 1000)
  const messageDate = new Date(date.getFullYear(), date.getMonth(), date.getDate())
  
  if (messageDate.getTime() === today.getTime()) {
    // 今天
    return formatTime(time, 'HH:mm')
  } else if (messageDate.getTime() === yesterday.getTime()) {
    // 昨天
    return `昨天 ${formatTime(time, 'HH:mm')}`
  } else if (now.getFullYear() === date.getFullYear()) {
    // 今年
    return formatTime(time, 'MM-DD HH:mm')
  } else {
    // 其他年份
    return formatTime(time, 'YYYY-MM-DD HH:mm')
  }
}

/**
 * 获取时间戳
 * @returns {number} 当前时间戳
 */
export function getTimestamp() {
  return Date.now()
}

/**
 * 解析时间戳
 * @param {number} timestamp 时间戳
 * @returns {Date} Date对象
 */
export function parseTimestamp(timestamp) {
  return new Date(timestamp)
}

/**
 * 检查是否为今天
 * @param {string|Date} time 时间
 * @returns {boolean} 是否为今天
 */
export function isToday(time) {
  if (!time) return false
  
  const date = new Date(time)
  if (isNaN(date.getTime())) return false
  
  const now = new Date()
  return date.getFullYear() === now.getFullYear() &&
         date.getMonth() === now.getMonth() &&
         date.getDate() === now.getDate()
}

/**
 * 检查是否为昨天
 * @param {string|Date} time 时间
 * @returns {boolean} 是否为昨天
 */
export function isYesterday(time) {
  if (!time) return false
  
  const date = new Date(time)
  if (isNaN(date.getTime())) return false
  
  const yesterday = new Date()
  yesterday.setDate(yesterday.getDate() - 1)
  
  return date.getFullYear() === yesterday.getFullYear() &&
         date.getMonth() === yesterday.getMonth() &&
         date.getDate() === yesterday.getDate()
}

/**
 * 获取时间差（毫秒）
 * @param {string|Date} startTime 开始时间
 * @param {string|Date} endTime 结束时间
 * @returns {number} 时间差（毫秒）
 */
export function getTimeDiff(startTime, endTime = new Date()) {
  const start = new Date(startTime)
  const end = new Date(endTime)
  
  if (isNaN(start.getTime()) || isNaN(end.getTime())) {
    return 0
  }
  
  return end.getTime() - start.getTime()
}

/**
 * 格式化持续时间
 * @param {number} milliseconds 毫秒数
 * @returns {string} 格式化后的持续时间
 */
export function formatDuration(milliseconds) {
  const seconds = Math.floor(milliseconds / 1000)
  const minutes = Math.floor(seconds / 60)
  const hours = Math.floor(minutes / 60)
  const days = Math.floor(hours / 24)
  
  if (days > 0) {
    return `${days}天${hours % 24}小时`
  } else if (hours > 0) {
    return `${hours}小时${minutes % 60}分钟`
  } else if (minutes > 0) {
    return `${minutes}分钟${seconds % 60}秒`
  } else {
    return `${seconds}秒`
  }
}
