import http from './http'

export default {
  getSystemStats() {
    return http.get('/admin/system/stats')
  },
  
  getSystemLogs(params = {}) {
    return http.get('/admin/system/logs', { params })
  },
  
  getSystemLog(id) {
    return http.get(`/admin/system/logs/${id}`)
  },
  
  getAllTasks(params = {}) {
    return http.get('/admin/tasks/all', { params })
  },
  
  forceTaskStatus(taskId, data) {
    return http.put(`/admin/tasks/${taskId}/force-status`, data)
  },
  
  getUserTasks(userId, params = {}) {
    return http.get(`/admin/users/${userId}/tasks`, { params })
  },
  
  getHealthCheck() {
    return http.get('/admin/system/health')
  },
  
  cleanupOldData(days = 30) {
    return http.post('/admin/system/cleanup', null, { params: { days } })
  }
}
