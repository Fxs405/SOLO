import http from './http'

export default {
  createTask(data) {
    return http.post('/tasks', data)
  },
  
  getTasks(params = {}) {
    return http.get('/tasks', { params })
  },
  
  getTask(id) {
    return http.get(`/tasks/${id}`)
  },
  
  uploadData(taskId, formData, onUploadProgress) {
    return http.post(`/tasks/${taskId}/upload`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress
    })
  },
  
  processTask(taskId) {
    return http.post(`/tasks/${taskId}/process`)
  },
  
  inferTask(taskId) {
    return http.post(`/tasks/${taskId}/infer`)
  },
  
  explainTask(taskId) {
    return http.post(`/tasks/${taskId}/explain`)
  },
  
  getTaskLogs(taskId, params = {}) {
    return http.get(`/tasks/${taskId}/logs`, { params })
  },
  
  retryTask(taskId) {
    return http.post(`/tasks/${taskId}/retry`)
  },
  
  deleteTask(taskId) {
    return http.delete(`/tasks/${taskId}`)
  },
  
  getDashboardStats() {
    return http.get('/dashboard/stats')
  }
}
