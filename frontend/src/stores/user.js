import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api'

export const useUserStore = defineStore('user', () => {
  const token = ref(localStorage.getItem('token') || '')
  const refreshToken = ref(localStorage.getItem('refreshToken') || '')
  const userInfo = ref(JSON.parse(localStorage.getItem('userInfo') || 'null'))

  const isLoggedIn = computed(() => !!token.value)
  const isAdmin = computed(() => userInfo.value?.role === 'admin')
  const username = computed(() => userInfo.value?.username || '')
  const email = computed(() => userInfo.value?.email || '')
  const userId = computed(() => userInfo.value?.id || null)

  async function login(credentials) {
    try {
      const response = await api.auth.login(credentials)
      const { access_token, refresh_token, user } = response.data
      
      token.value = access_token
      refreshToken.value = refresh_token
      userInfo.value = user
      
      localStorage.setItem('token', access_token)
      localStorage.setItem('refreshToken', refresh_token)
      localStorage.setItem('userInfo', JSON.stringify(user))
      
      ElMessage.success('登录成功')
      return true
    } catch (error) {
      const message = error.response?.data?.error || '登录失败'
      ElMessage.error(message)
      return false
    }
  }

  async function register(userData) {
    try {
      await api.auth.register(userData)
      ElMessage.success('注册成功，请登录')
      return true
    } catch (error) {
      const message = error.response?.data?.error || '注册失败'
      ElMessage.error(message)
      return false
    }
  }

  async function logout() {
    token.value = ''
    refreshToken.value = ''
    userInfo.value = null
    
    localStorage.removeItem('token')
    localStorage.removeItem('refreshToken')
    localStorage.removeItem('userInfo')
    
    ElMessage.success('已退出登录')
  }

  async function refreshAccessToken() {
    try {
      const response = await api.auth.refresh()
      const { access_token } = response.data
      
      token.value = access_token
      localStorage.setItem('token', access_token)
      
      return access_token
    } catch (error) {
      logout()
      throw error
    }
  }

  async function fetchUserInfo() {
    try {
      const response = await api.auth.getProfile()
      userInfo.value = response.data
      localStorage.setItem('userInfo', JSON.stringify(response.data))
      return response.data
    } catch (error) {
      console.error('获取用户信息失败:', error)
      return null
    }
  }

  async function updateProfile(data) {
    try {
      const response = await api.auth.updateProfile(data)
      userInfo.value = response.data.user
      localStorage.setItem('userInfo', JSON.stringify(response.data.user))
      ElMessage.success('资料更新成功')
      return true
    } catch (error) {
      const message = error.response?.data?.error || '更新失败'
      ElMessage.error(message)
      return false
    }
  }

  return {
    token,
    refreshToken,
    userInfo,
    isLoggedIn,
    isAdmin,
    username,
    email,
    userId,
    login,
    register,
    logout,
    refreshAccessToken,
    fetchUserInfo,
    updateProfile
  }
})
