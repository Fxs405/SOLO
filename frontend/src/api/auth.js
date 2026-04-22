import http from './http'

export default {
  login(data) {
    return http.post('/auth/login', data)
  },
  
  register(data) {
    return http.post('/auth/register', data)
  },
  
  refresh() {
    return http.post('/auth/refresh')
  },
  
  getProfile() {
    return http.get('/auth/profile')
  },
  
  updateProfile(data) {
    return http.put('/auth/profile', data)
  },
  
  getUsers(params = {}) {
    return http.get('/auth/users', { params })
  },
  
  getUser(id) {
    return http.get(`/auth/users/${id}`)
  },
  
  updateUser(id, data) {
    return http.put(`/auth/users/${id}`, data)
  },
  
  deleteUser(id) {
    return http.delete(`/auth/users/${id}`)
  },
  
  initAdmin() {
    return http.post('/auth/admin/init')
  }
}
