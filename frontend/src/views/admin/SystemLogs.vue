<template>
  <div>
    <el-page-header @back="$router.back()" content="系统日志" />
    
    <el-card style="margin-top: 20px;">
      <el-form :inline="true" :model="filters" style="margin-bottom: 16px;">
        <el-form-item label="日志级别">
          <el-select v-model="filters.level" placeholder="全部级别" clearable @change="fetchLogs">
            <el-option label="INFO" value="INFO" />
            <el-option label="WARNING" value="WARNING" />
            <el-option label="ERROR" value="ERROR" />
          </el-select>
        </el-form-item>
        <el-form-item label="模块">
          <el-select v-model="filters.module" placeholder="全部模块" clearable @change="fetchLogs">
            <el-option label="认证" value="auth" />
            <el-option label="任务" value="task" />
            <el-option label="管理员" value="admin" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="fetchLogs">
            <el-icon><Search /></el-icon>
            搜索
          </el-button>
          <el-button @click="clearFilters">
            重置
          </el-button>
        </el-form-item>
      </el-form>
      
      <el-table :data="logs" style="width: 100%;" v-loading="loading">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="log_level" label="级别" width="100">
          <template #default="scope">
            <el-tag :type="getLogTagType(scope.row.log_level)" size="small">
              {{ scope.row.log_level }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="module" label="模块" width="100">
          <template #default="scope">
            <el-tag size="small" type="info">{{ scope.row.module || '-' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="message" label="消息" min-width="300">
          <template #default="scope">
            <span :class="getLogLevelClass(scope.row.log_level)">
              {{ scope.row.message }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="user_id" label="用户ID" width="100">
          <template #default="scope">
            {{ scope.row.user_id || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="request_path" label="请求路径" min-width="150">
          <template #default="scope">
            {{ scope.row.request_path || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="request_method" label="方法" width="80">
          <template #default="scope">
            <el-tag v-if="scope.row.request_method" size="small" :type="getMethodType(scope.row.request_method)">
              {{ scope.row.request_method }}
            </el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column prop="ip_address" label="IP地址" width="120">
          <template #default="scope">
            {{ scope.row.ip_address || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="时间" width="180">
          <template #default="scope">
            {{ formatDate(scope.row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="80" fixed="right">
          <template #default="scope">
            <el-button type="primary" link @click="viewLogDetail(scope.row)">
              详情
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      
      <div style="margin-top: 20px; text-align: right;">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.perPage"
          :page-sizes="[20, 50, 100, 200]"
          :total="pagination.total"
          layout="total, sizes, prev, pager, next"
          @size-change="fetchLogs"
          @current-change="fetchLogs"
        />
      </div>
    </el-card>
    
    <el-dialog v-model="detailDialogVisible" title="日志详情" width="600px">
      <el-descriptions :column="1" border v-if="selectedLog">
        <el-descriptions-item label="ID">{{ selectedLog.id }}</el-descriptions-item>
        <el-descriptions-item label="级别">
          <el-tag :type="getLogTagType(selectedLog.log_level)">
            {{ selectedLog.log_level }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="模块">{{ selectedLog.module || '-' }}</el-descriptions-item>
        <el-descriptions-item label="消息">
          <div style="word-break: break-all; white-space: pre-wrap;">
            {{ selectedLog.message }}
          </div>
        </el-descriptions-item>
        <el-descriptions-item label="用户ID">{{ selectedLog.user_id || '-' }}</el-descriptions-item>
        <el-descriptions-item label="请求路径">{{ selectedLog.request_path || '-' }}</el-descriptions-item>
        <el-descriptions-item label="请求方法">
          <el-tag v-if="selectedLog.request_method" :type="getMethodType(selectedLog.request_method)">
            {{ selectedLog.request_method }}
          </el-tag>
          <span v-else>-</span>
        </el-descriptions-item>
        <el-descriptions-item label="IP地址">{{ selectedLog.ip_address || '-' }}</el-descriptions-item>
        <el-descriptions-item label="记录时间">{{ formatDate(selectedLog.created_at) }}</el-descriptions-item>
      </el-descriptions>
      <template #footer>
        <el-button @click="detailDialogVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api'

const loading = ref(false)
const logs = ref([])
const detailDialogVisible = ref(false)
const selectedLog = ref(null)

const filters = reactive({
  level: '',
  module: ''
})

const pagination = reactive({
  page: 1,
  perPage: 50,
  total: 0
})

const getLogLevelClass = (level) => {
  const map = {
    'INFO': 'log-level-info',
    'WARNING': 'log-level-warning',
    'ERROR': 'log-level-error'
  }
  return map[level] || ''
}

const getLogTagType = (level) => {
  const map = {
    'INFO': 'primary',
    'WARNING': 'warning',
    'ERROR': 'danger'
  }
  return map[level] || 'info'
}

const getMethodType = (method) => {
  const map = {
    'GET': 'success',
    'POST': 'primary',
    'PUT': 'warning',
    'DELETE': 'danger',
    'PATCH': 'info'
  }
  return map[method] || 'info'
}

const formatDate = (dateStr) => {
  if (!dateStr) return '-'
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN')
}

const fetchLogs = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      per_page: pagination.perPage
    }
    if (filters.level) {
      params.level = filters.level
    }
    if (filters.module) {
      params.module = filters.module
    }
    
    const response = await api.admin.getSystemLogs(params)
    logs.value = response.data.logs || []
    pagination.total = response.data.total || 0
  } catch (error) {
    console.error('获取日志失败:', error)
  } finally {
    loading.value = false
  }
}

const clearFilters = () => {
  filters.level = ''
  filters.module = ''
  pagination.page = 1
  fetchLogs()
}

const viewLogDetail = (log) => {
  selectedLog.value = log
  detailDialogVisible.value = true
}

onMounted(() => {
  fetchLogs()
})
</script>
