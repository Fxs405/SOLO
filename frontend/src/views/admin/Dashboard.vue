<template>
  <div>
    <el-page-header @back="$router.back()" content="系统概览" />
    
    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="6">
        <el-card class="stat-card">
          <el-icon :size="32" color="#409eff"><UserFilled /></el-icon>
          <div class="stat-value" style="color: #409eff;">{{ stats?.users?.total || 0 }}</div>
          <div class="stat-label">总用户数</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card">
          <el-icon :size="32" color="#67c23a"><DocumentChecked /></el-icon>
          <div class="stat-value" style="color: #67c23a;">{{ stats?.tasks?.total || 0 }}</div>
          <div class="stat-label">总任务数</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card">
          <el-icon :size="32" color="#e6a23c"><Clock /></el-icon>
          <div class="stat-value" style="color: #e6a23c;">{{ stats?.activity?.tasks_last_24h || 0 }}</div>
          <div class="stat-label">24小时任务</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card">
          <el-icon :size="32" color="#f56c6c"><Warning /></el-icon>
          <div class="stat-value" style="color: #f56c6c;">{{ stats?.activity?.error_logs_last_24h || 0 }}</div>
          <div class="stat-label">24小时错误</div>
        </el-card>
      </el-col>
    </el-row>
    
    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="12">
        <el-card>
          <template #header>
            <div style="display: flex; justify-content: space-between; align-items: center;">
              <span>用户统计</span>
              <el-button type="text" @click="$router.push('/admin/users')">管理用户</el-button>
            </div>
          </template>
          
          <el-row :gutter="20">
            <el-col :span="8">
              <div style="text-align: center; padding: 16px; background: #ecf5ff; border-radius: 8px;">
                <div style="font-size: 28px; font-weight: bold; color: #409eff;">
                  {{ stats?.users?.active || 0 }}
                </div>
                <div style="color: #606266; font-size: 14px;">活跃用户</div>
              </div>
            </el-col>
            <el-col :span="8">
              <div style="text-align: center; padding: 16px; background: #fdf6ec; border-radius: 8px;">
                <div style="font-size: 28px; font-weight: bold; color: #e6a23c;">
                  {{ stats?.users?.admin || 0 }}
                </div>
                <div style="color: #606266; font-size: 14px;">管理员</div>
              </div>
            </el-col>
            <el-col :span="8">
              <div style="text-align: center; padding: 16px; background: #fef0f0; border-radius: 8px;">
                <div style="font-size: 28px; font-weight: bold; color: #f56c6c;">
                  {{ stats?.users?.inactive || 0 }}
                </div>
                <div style="color: #606266; font-size: 14px;">禁用用户</div>
              </div>
            </el-col>
          </el-row>
        </el-card>
      </el-col>
      
      <el-col :span="12">
        <el-card>
          <template #header>
            <div style="display: flex; justify-content: space-between; align-items: center;">
              <span>任务统计</span>
              <el-button type="text" @click="$router.push('/admin/tasks')">管理任务</el-button>
            </div>
          </template>
          
          <div ref="taskChartRef" class="chart-container" style="height: 250px;"></div>
        </el-card>
      </el-col>
    </el-row>
    
    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="12">
        <el-card>
          <template #header>
            <div style="display: flex; justify-content: space-between; align-items: center;">
              <span>系统健康状态</span>
              <el-button type="primary" link @click="checkHealth">
                <el-icon><Refresh /></el-icon>
                刷新
              </el-button>
            </div>
          </template>
          
          <el-table :data="healthStatus" style="width: 100%;">
            <el-table-column prop="name" label="组件" width="150" />
            <el-table-column prop="status" label="状态" width="120">
              <template #default="scope">
                <el-tag :type="scope.row.status === 'healthy' || scope.row.status === 'available' ? 'success' : 'danger'">
                  {{ scope.row.status === 'healthy' || scope.row.status === 'available' ? '正常' : '异常' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="details" label="详情">
              <template #default="scope">
                <span v-if="scope.row.version">版本: {{ scope.row.version }}</span>
                <span v-else-if="scope.row.cuda_available !== undefined">
                  CUDA: {{ scope.row.cuda_available ? '可用' : '不可用' }}
                </span>
                <span v-else>-</span>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
      
      <el-col :span="12">
        <el-card>
          <template #header>
            <div style="display: flex; justify-content: space-between; align-items: center;">
              <span>最近系统日志</span>
              <el-button type="text" @click="$router.push('/admin/logs')">查看全部</el-button>
            </div>
          </template>
          
          <div class="feature-list">
            <div v-for="log in recentLogs" :key="log.id" class="log-item">
              <div style="display: flex; align-items: center;">
                <el-tag :type="getLogTagType(log.log_level)" size="small" style="margin-right: 8px;">
                  {{ log.log_level }}
                </el-tag>
                <span :class="getLogLevelClass(log.log_level)" style="flex: 1;">
                  {{ log.message }}
                </span>
              </div>
              <div style="margin-top: 4px; color: #909399; font-size: 12px;">
                <span v-if="log.module">模块: {{ log.module }} | </span>
                {{ formatDate(log.created_at) }}
              </div>
            </div>
            <el-empty v-if="recentLogs.length === 0" description="暂无日志" />
          </div>
        </el-card>
      </el-col>
    </el-row>
    
    <el-card style="margin-top: 20px;">
      <template #header>
        <span>系统维护</span>
      </template>
      
      <el-row :gutter="20">
        <el-col :span="8">
          <el-card shadow="hover" style="cursor: pointer;" @click="showCleanupDialog = true">
            <div style="text-align: center;">
              <el-icon :size="40" color="#e6a23c"><Delete /></el-icon>
              <h4 style="margin-top: 12px;">数据清理</h4>
              <p style="color: #909399; font-size: 13px; margin-top: 8px;">清理过期日志和临时文件</p>
            </div>
          </el-card>
        </el-col>
        <el-col :span="8">
          <el-card shadow="hover" style="cursor: pointer;" @click="checkHealth">
            <div style="text-align: center;">
              <el-icon :size="40" color="#409eff"><Monitor /></el-icon>
              <h4 style="margin-top: 12px;">健康检查</h4>
              <p style="color: #909399; font-size: 13px; margin-top: 8px;">检查系统各组件状态</p>
            </div>
          </el-card>
        </el-col>
        <el-col :span="8">
          <el-card shadow="hover" style="cursor: pointer;" @click="$router.push('/admin/settings')">
            <div style="text-align: center;">
              <el-icon :size="40" color="#67c23a"><Setting /></el-icon>
              <h4 style="margin-top: 12px;">系统设置</h4>
              <p style="color: #909399; font-size: 13px; margin-top: 8px;">配置系统参数</p>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </el-card>
    
    <el-dialog v-model="showCleanupDialog" title="数据清理" width="400px">
      <el-form label-width="100px">
        <el-form-item label="清理天数">
          <el-select v-model="cleanupDays" style="width: 200px;">
            <el-option :label="7 + ' 天前'" :value="7" />
            <el-option :label="14 + ' 天前'" :value="14" />
            <el-option :label="30 + ' 天前'" :value="30" />
            <el-option :label="90 + ' 天前'" :value="90" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCleanupDialog = false">取消</el-button>
        <el-button type="primary" @click="runCleanup" :loading="cleanupLoading">确认清理</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import * as echarts from 'echarts'
import api from '@/api'

const stats = ref(null)
const healthStatus = ref([])
const recentLogs = ref([])
const taskChartRef = ref(null)
let taskChart = null

const showCleanupDialog = ref(false)
const cleanupDays = ref(30)
const cleanupLoading = ref(false)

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

const formatDate = (dateStr) => {
  if (!dateStr) return '-'
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN')
}

const initTaskChart = () => {
  if (!taskChartRef.value || !stats.value) return
  
  taskChart = echarts.init(taskChartRef.value)
  
  const option = {
    tooltip: {
      trigger: 'item',
      formatter: '{b}: {c} ({d}%)'
    },
    legend: {
      orient: 'vertical',
      right: 10,
      top: 'center'
    },
    series: [
      {
        type: 'pie',
        radius: ['40%', '70%'],
        center: ['35%', '50%'],
        avoidLabelOverlap: false,
        itemStyle: {
          borderRadius: 10,
          borderColor: '#fff',
          borderWidth: 2
        },
        label: {
          show: false
        },
        emphasis: {
          label: {
            show: true,
            fontSize: 14,
            fontWeight: 'bold'
          }
        },
        data: [
          { value: stats.value.tasks?.completed || 0, name: '已完成', itemStyle: { color: '#67c23a' } },
          { value: stats.value.tasks?.running || 0, name: '进行中', itemStyle: { color: '#409eff' } },
          { value: stats.value.tasks?.failed || 0, name: '失败', itemStyle: { color: '#f56c6c' } },
          { value: (stats.value.tasks?.total || 0) - (stats.value.tasks?.completed || 0) - (stats.value.tasks?.running || 0) - (stats.value.tasks?.failed || 0), name: '等待中', itemStyle: { color: '#909399' } }
        ].filter(d => d.value > 0)
      }
    ]
  }
  
  taskChart.setOption(option)
}

const fetchStats = async () => {
  try {
    const response = await api.admin.getSystemStats()
    stats.value = response.data
    
    await nextTick()
    initTaskChart()
  } catch (error) {
    console.error('获取统计数据失败:', error)
  }
}

const checkHealth = async () => {
  try {
    const response = await api.admin.getHealthCheck()
    const components = response.data.components
    
    healthStatus.value = [
      { name: '数据库', status: components.database, details: '' },
      { name: '存储', status: components.storage, details: '' },
      { name: 'PyTorch', status: components.torch, details: components.torch_version },
      { name: 'SHAP', status: components.shap, details: '' },
      { name: 'Matplotlib', status: components.matplotlib, details: '' }
    ]
    
    ElMessage.success('健康检查完成')
  } catch (error) {
    ElMessage.error('健康检查失败')
  }
}

const fetchRecentLogs = async () => {
  try {
    const response = await api.admin.getSystemLogs({ page: 1, per_page: 10 })
    recentLogs.value = response.data.logs || []
  } catch (error) {
    console.error('获取日志失败:', error)
  }
}

const runCleanup = async () => {
  cleanupLoading.value = true
  try {
    await api.admin.cleanupOldData(cleanupDays.value)
    ElMessage.success('清理完成')
    showCleanupDialog.value = false
    fetchStats()
  } catch (error) {
    ElMessage.error('清理失败')
  } finally {
    cleanupLoading.value = false
  }
}

onMounted(() => {
  fetchStats()
  checkHealth()
  fetchRecentLogs()
})
</script>
