import axios from 'axios';
import type {
  User, Token, LoginForm, RegisterForm, Task, TaskLog, Result,
  TaskOverview, DashboardStats
} from '@/types';

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
});

api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('access_token');
      localStorage.removeItem('current_user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export const authApi = {
  login: (data: LoginForm): Promise<{ data: Token }> => 
    api.post('/auth/login', data),
  
  register: (data: RegisterForm): Promise<{ data: User }> => 
    api.post('/auth/register', data),
  
  getCurrentUser: (): Promise<{ data: User }> => 
    api.get('/auth/me'),
  
  updateUser: (data: Partial<RegisterForm>): Promise<{ data: User }> => 
    api.put('/auth/me', data),
};

export const taskApi = {
  create: (data: { task_name: string; description?: string }): Promise<{ data: Task }> =>
    api.post('/data-inflow/tasks', data),
  
  list: (params?: { skip?: number; limit?: number }): Promise<{ data: Task[] }> =>
    api.get('/data-inflow/tasks', { params }),
  
  get: (taskId: number): Promise<{ data: Task }> =>
    api.get(`/data-inflow/tasks/${taskId}`),
  
  update: (taskId: number, data: { task_name?: string; description?: string }): Promise<{ data: Task }> =>
    api.put(`/data-inflow/tasks/${taskId}`, data),
  
  delete: (taskId: number): Promise<void> =>
    api.delete(`/data-inflow/tasks/${taskId}`),
  
  uploadGeneExpression: (taskId: number, file: File): Promise<any> => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post(`/data-inflow/tasks/${taskId}/upload/gene-expression`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  
  uploadMethylation: (taskId: number, file: File): Promise<any> => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post(`/data-inflow/tasks/${taskId}/upload/methylation`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  
  uploadCNV: (taskId: number, file: File): Promise<any> => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post(`/data-inflow/tasks/${taskId}/upload/cnv`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
};

export const processingApi = {
  start: (taskId: number): Promise<any> =>
    api.post('/processing/start', { task_id: taskId }),
  
  getStatus: (taskId: number): Promise<{ data: Task }> =>
    api.get(`/processing/status/${taskId}`),
  
  retry: (taskId: number): Promise<any> =>
    api.post(`/processing/retry/${taskId}`),
};

export const inferenceApi = {
  start: (taskId: number): Promise<any> =>
    api.post('/inference/start', { task_id: taskId }),
  
  getStatus: (taskId: number): Promise<{ data: Task }> =>
    api.get(`/inference/status/${taskId}`),
  
  getResult: (taskId: number): Promise<{ data: Result }> =>
    api.get(`/inference/result/${taskId}`),
};

export const explanationApi = {
  start: (taskId: number): Promise<any> =>
    api.post('/explanation/start', { task_id: taskId }),
  
  getStatus: (taskId: number): Promise<{ data: Task }> =>
    api.get(`/explanation/status/${taskId}`),
  
  getResult: (taskId: number): Promise<any> =>
    api.get(`/explanation/result/${taskId}`),
};

export const resultsApi = {
  listCompleted: (params?: { skip?: number; limit?: number }): Promise<{ data: any[] }> =>
    api.get('/results/tasks', { params }),
  
  getOverview: (taskId: number): Promise<{ data: TaskOverview }> =>
    api.get(`/results/task/${taskId}/overview`),
  
  getLogs: (taskId: number, params?: { skip?: number; limit?: number }): Promise<{ data: TaskLog[] }> =>
    api.get(`/results/task/${taskId}/logs`, { params }),
  
  getResult: (taskId: number): Promise<{ data: Result }> =>
    api.get(`/results/task/${taskId}/result`),
};

export const adminApi = {
  getDashboard: (): Promise<{ data: DashboardStats }> =>
    api.get('/admin/dashboard'),
  
  listUsers: (params?: { skip?: number; limit?: number }): Promise<{ data: User[] }> =>
    api.get('/admin/users', { params }),
  
  getUser: (userId: number): Promise<{ data: User }> =>
    api.get(`/admin/users/${userId}`),
  
  updateUser: (userId: number, data: any): Promise<{ data: User }> =>
    api.put(`/admin/users/${userId}`, data),
  
  toggleActive: (userId: number): Promise<{ data: User }> =>
    api.patch(`/admin/users/${userId}/toggle-active`),
  
  toggleAdmin: (userId: number): Promise<{ data: User }> =>
    api.patch(`/admin/users/${userId}/toggle-admin`),
  
  listTasks: (params?: { skip?: number; limit?: number; status?: string }): Promise<{ data: Task[] }> =>
    api.get('/admin/tasks', { params }),
  
  getTaskDetail: (taskId: number): Promise<{ data: any }> =>
    api.get(`/admin/tasks/${taskId}`),
  
  deleteTask: (taskId: number): Promise<void> =>
    api.delete(`/admin/tasks/${taskId}`),
  
  getErrors: (params?: { limit?: number }): Promise<{ data: any }> =>
    api.get('/admin/errors', { params }),
};

export default api;
