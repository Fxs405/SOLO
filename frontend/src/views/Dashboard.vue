<template>
  <div>
    <el-page-header @back="$router.back()" content="仪表盘">
      <template #extra>
        <el-button type="primary" @click="goToCreateTask">
          <el-icon><Plus /></el-icon>
          创建任务
        </el-button>
      </template>
    </el-page-header>
    
    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="6">
        <el-card class="stat-card">
          <el-icon :size="32" color="#409eff"><Document /></el-icon>
          <div class="stat-value" style="color: #409eff;">{{ stats.total_tasks }}</div>
          <div class="stat-label">总任务数</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card">
          <el-icon :size="32" color="#67c23a"><CircleCheck /></el-icon>
          <div class="stat-value" style="color: #67c23a;">{{ stats.completed_tasks }}</div>
          <div class="stat-label">已完成</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card">
          <el-icon :size="32" color="#e6a23c"><Loading /></el-icon>
          <div class="stat-value" style="color: #e6a23c;">{{ stats.running_tasks }}</div>
          <div class="stat-label">进行中</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card">
          <el-icon :size="32" color="#f56c6c"><CircleClose /></el-icon>
          <div class="stat-value" style="color: #f56c6c;">{{ stats.failed_tasks }}</div>
          <div class="stat-label">失败</div>
        </el-card>
      </el-col>
    </el-row>
    
    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="16">
        <el-card>
          <template #header>
            <div style="display: flex; justify-content: space-between; align-items: center;">
              <span>最近任务</span>
              <el-button type="text" @click="$router.push('/tasks')">查看全部</el-button>
            </div>
          </template>
          
          <el-table :data="recentTasks" style="width: 100%;" v-loading="loading">
            <el-table-column prop="task_name" label="任务名称" min-width="180">
              <template #default="scope">
                <el-button type="text" @click="viewTask(scope.row.id)">
                  {{ scope.row.task_name }}
                </el-button>
              </template>
            </el-table-column>
            <el-table-column prop="status" label="状态" width="120">
              <template #default="scope">
                <span :class="['status-badge', getStatusClass(scope.row.status)]">
                  {{ getStatusText(scope.row.status) }}
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="sample_count" label="样本数" width="100" />
            <el-table-column prop="feature_count" label="特征数" width="100" />
            <el-table-column prop="created_at" label="创建时间" width="180">
              <template #default="scope">
                {{ formatDate(scope.row.created_at) }}
              </template>
            </el-table-column>
          </el-table>
          
          <el-empty v-if="recentTasks.length === 0 && !loading" description="暂无任务">
            <el-button type="primary" @click="goToCreateTask">创建第一个任务</el-button>
          </el-empty>
        </el-card>
      </el-col>
      
      <el-col :span="8">
        <el-card>
          <template #header>
            <span>任务状态分布</span>
          </template>
          <div ref="chartRef" class="chart-container" style="height: 300px;"></div>
        </el-card>
        
        <el-card style="margin-top: 20px;">
          <template #header>
            <span>快速指南</span>
          </template>
          <el-timeline>
            <el-timeline-item timestamp="第一步" placement="top">
              <el-card>
                <h4>上传数据</h4>
                <p style="color: #909399; font-size: 13px;">支持基因表达、甲基化、CNV数据</p>
              </el-card>
            </el-timeline-item>
            <el-timeline-item timestamp="第二步" placement="top">
              <el-card>
                <h4>数据预处理</h4>
                <p style="color: #909399; font-size: 13px;">AI智能体自动选择处理策略</p>
              </el-card>
            </el-timeline-item>
            <el-timeline-item timestamp="第三步" placement="top">
              <el-card>
                <h4>模型推理</h4>
                <p style="color: #909399; font-size: 13px;">深度学习模型诊断分析</p>
              </el-card>
            </el-timeline-item>
            <el-timeline-item timestamp="第四步" placement="top">
              <el-card>
                <h4>结果解释</h4>
                <p style="color: #909399; font-size: 13px;">SHAP可视化关键特征贡献</p>
              </el-card>
            </el-timeline-item>
          </el-timeline>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import api from '@/api'

const router = useRouter()

const loading = ref(false)
const chartRef = ref(null)
let chart = null

const stats = ref({
  total_tasks: 0,
  completed_tasks: 0,
  running_tasks: 0,
  failed_tasks: 0
})

const recentTasks = ref([])

const goToCreateTask = () => {
  router.push('/tasks/create')
}

const viewTask = (id) => {
  router.push(`/tasks/${id}`)
}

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

const formatDate = (dateStr) => {
  if (!dateStr) return '-'
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN')
}

const initChart = () => {
  if (!chartRef.value) return
  
  chart = echarts.init(chartRef.value)
  
  const option = {
    tooltip: {
      trigger: 'item'
    },
    legend: {
      orient: 'vertical',
      left: 'left'
    },
    series: [
      {
        name: '任务状态',
        type: 'pie',
        radius: ['40%', '70%'],
        avoidLabelOverlap: false,
        itemStyle: {
          borderRadius: 10,
          borderColor: '#fff',
          borderWidth: 2
        },
        label: {
          show: false,
          position: 'center'
        },
        emphasis: {
          label: {
            show: true,
            fontSize: 16,
            fontWeight: 'bold'
          }
        },
        labelLine: {
          show: false
        },
        data: [
          { value: stats.value.completed_tasks, name: '已完成', itemStyle: { color: '#67c23a' } },
          { value: stats.value.running_tasks, name: '进行中', itemStyle: { color: '#e6a23c' } },
          { value: stats.value.failed_tasks, name: '失败', itemStyle: { color: '#f56c6c' } },
          { 
            value: stats.value.total_tasks - stats.value.completed_tasks - stats.value.running_tasks - stats.value.failed_tasks, 
            name: '等待中', 
            itemStyle: { color: '#909399' } 
          }
        ].filter(d => d.value > 0)
      }
    ]
  }
  
  chart.setOption(option)
}

const fetchData = async () => {
  loading.value = true
  try {
    const [statsRes, tasksRes] = await Promise.all([
      api.task.getDashboardStats(),
      api.task.getTasks({ page: 1, per_page: 10 })
    ])
    
    stats.value = statsRes.data
    recentTasks.value = tasksRes.data.tasks || []
    
    await nextTick()
    initChart()
  } catch (error) {
    console.error('获取数据失败:', error)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  fetchData()
})
</script>
