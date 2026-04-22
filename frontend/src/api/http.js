import axios from 'axios'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/stores/user'

const instance = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

instance.interceptors.request.use(
  (config) => {
    const userStore = useUserStore()
    if (userStore.token) {
      config.headers.Authorization = `Bearer ${userStore.token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

instance.interceptors.response.use(
  (response) => {
    return response
  },
  async (error) => {
    const originalRequest = error.config
    
    if (error.response) {
      const status = error.response.status
      
      if (status === 401 && !originalRequest._retry) {
        originalRequest._retry = true
        const userStore = useUserStore()
        
        try {
          await userStore.refreshAccessToken()
          originalRequest.headers.Authorization = `Bearer ${userStore.token}`
          return instance(originalRequest)
        } catch (refreshError) {
          userStore.logout()
          window.location.href = '/login'
          return Promise.reject(refreshError)
        }
      }
      
      if (status === 403) {
        ElMessage.error('没有权限访问此资源')
      } else if (status === 404) {
        ElMessage.error('请求的资源不存在')
      } else if (status === 500) {
        ElMessage.error('服务器内部错误')
      }
    } else if (error.code === 'ECONNABORTED') {
      ElMessage.error('请求超时，请稍后重试')
    } else {
      ElMessage.error('网络错误，请检查网络连接')
    }
    
    return Promise.reject(error)
  }
)

export default instance
