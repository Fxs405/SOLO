<template>
  <div>
    <el-page-header @back="$router.back()" content="任务管理（管理员）" />
    
    <el-card style="margin-top: 20px;">
      <el-form :inline="true" :model="filters" style="margin-bottom: 16px;">
        <el-form-item label="状态">
          <el-select v-model="filters.status" placeholder="全部状态" clearable @change="fetchTasks">
            <el-option label="等待中" value="pending" />
            <el-option label="已上传" value="uploaded" />
            <el-option label="处理中" value="processing" />
            <el-option label="推理中" value="inferencing" />
            <el-option label="已完成" value="completed" />
            <el-option label="失败" value="failed" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="fetchTasks">
            <el-icon><Search /></el-icon>
            搜索
          </el-button>
        </el-form-item>
      </el-form>
      
      <el-table :data="tasks" style="width: 100%;" v-loading="loading">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="task_name" label="任务名称" min-width="200">
          <template #default="scope">
            <el-button type="text" @click="viewTask(scope.row.id)">
              {{ scope.row.task_name }}
            </el-button>
          </template>
        </el-table-column>
        <el-table-column prop="username" label="所属用户" width="120">
          <template #default="scope">
            <el-tag size="small">{{ scope.row.username || 'Unknown' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="scope">
            <span :class="['status-badge', getStatusClass(scope.row.status)]">
              {{ getStatusText(scope.row.status) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="data_type" label="数据类型" width="120">
          <template #default="scope">
            {{ getDataTypeText(scope.row.data_type) }}
          </template>
        </el-table-column>
        <el-table-column prop="sample_count" label="样本数" width="80" />
        <el-table-column prop="feature_count" label="特征数" width="80" />
        <el-table-column prop="retry_count" label="重试" width="80">
          <template #default="scope">
            {{ scope.row.retry_count }} / {{ scope.row.max_retries }}
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="scope">
            {{ formatDate(scope.row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="250" fixed="right">
          <template #default="scope">
            <el-button type="primary" link @click="viewTask(scope.row.id)">
              详情
            </el-button>
            <el-popover
              placement="top"
              width="200"
              trigger="click"
            >
              <template #reference>
                <el-button type="warning" link>强制状态</el-button>
              </template>
              <div style="text-align: center; margin-bottom: 12px;">
                选择目标状态
              </div>
              <el-radio-group v-model="forceStatusMap[scope.row.id]" size="small">
                <el-radio value="pending">等待中</el-radio>
                <el-radio value="completed">已完成</el-radio>
                <el-radio value="failed">失败</el-radio>
              </el-radio-group>
              <div style="text-align: right; margin-top: 12px;">
                <el-button size="small" type="primary" @click="forceUpdateStatus(scope.row)">
                  确认
                </el-button>
              </div>
            </el-popover>
            <el-popconfirm
              title="确定要删除此任务吗？"
              @confirm="deleteTask(scope.row)"
            >
              <template #reference>
                <el-button type="danger" link>删除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>
      
      <div style="margin-top: 20px; text-align: right;">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.perPage"
          :page-sizes="[10, 20, 50, 100]"
          :total="pagination.total"
          layout="total, sizes, prev, pager, next"
          @size-change="fetchTasks"
          @current-change="fetchTasks"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '@/api'

const router = useRouter()

const loading = ref(false)
const tasks = ref([])
const forceStatusMap = reactive({})

const filters = reactive({
  status: ''
})

const pagination = reactive({
  page: 1,
  perPage: 20,
  total: 0
})

const getStatusClass = (status) => {
  const map = {
    'completed': 'status-completed',
    'pending': 'status-pending',
    'uploaded': 'status-pending',
    'processing': 'status-processing',
    'preprocessed': 'status-processing',
    'inferencing': 'status-processing',
    'failed': 'status-failed'
  }
  return map[status] || 'status-pending'
}

const getStatusText = (status) => {
  const map = {
    'pending': '等待中',
    'uploaded': '已上传',
    'processing': '处理中',
    'preprocessed': '预处理完成',
    'inferencing': '推理中',
    'completed': '已完成',
    'failed': '失败'
  }
  return map[status] || status
}

const getDataTypeText = (type) => {
  const map = {
    'gene_expression': '基因表达',
    'methylation': '甲基化',
    'cnv': 'CNV'
  }
  return map[type] || type || '-'
}

const formatDate = (dateStr) => {
  if (!dateStr) return '-'
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN')
}

const fetchTasks = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      per_page: pagination.perPage
    }
    if (filters.status) {
      params.status = filters.status
    }
    
    const response = await api.admin.getAllTasks(params)
    tasks.value = response.data.tasks || []
    pagination.total = response.data.total || 0
    
    tasks.value.forEach(task => {
      forceStatusMap[task.id] = task.status
    })
  } catch (error) {
    console.error('获取任务列表失败:', error)
  } finally {
    loading.value = false
  }
}

const viewTask = (id) => {
  router.push(`/tasks/${id}`)
}

const forceUpdateStatus = async (task) => {
  const newStatus = forceStatusMap[task.id]
  if (!newStatus) {
    ElMessage.warning('请选择目标状态')
    return
  }
  
  try {
    await api.admin.forceTaskStatus(task.id, { status: newStatus })
    ElMessage.success('状态已更新')
    fetchTasks()
  } catch (error) {
    ElMessage.error('更新失败')
  }
}

const deleteTask = async (task) => {
  try {
    await api.task.deleteTask(task.id)
    ElMessage.success('任务已删除')
    fetchTasks()
  } catch (error) {
    ElMessage.error('删除失败')
  }
}

onMounted(() => {
  fetchTasks()
})
</script>
