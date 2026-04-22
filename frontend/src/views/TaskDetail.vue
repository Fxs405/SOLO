<template>
  <div>
    <el-page-header @back="$router.back()" :content="task?.task_name || '任务详情'" />
    
    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="8">
        <el-card>
          <template #header>
            <span>任务信息</span>
          </template>
          
          <el-descriptions :column="1" border>
            <el-descriptions-item label="任务ID">{{ task?.id }}</el-descriptions-item>
            <el-descriptions-item label="任务名称">{{ task?.task_name }}</el-descriptions-item>
            <el-descriptions-item label="描述">{{ task?.description || '-' }}</el-descriptions-item>
            <el-descriptions-item label="状态">
              <span :class="['status-badge', getStatusClass(task?.status)]">
                {{ getStatusText(task?.status) }}
              </span>
            </el-descriptions-item>
            <el-descriptions-item label="数据类型">{{ getDataTypeText(task?.data_type) }}</el-descriptions-item>
            <el-descriptions-item label="样本数">{{ task?.sample_count || 0 }}</el-descriptions-item>
            <el-descriptions-item label="特征数">{{ task?.feature_count || 0 }}</el-descriptions-item>
            <el-descriptions-item label="预测结果">
              <el-tag :type="task?.prediction_result === 'Positive' ? 'danger' : 'success'" v-if="task?.prediction_result">
                {{ task?.prediction_result }}
              </el-tag>
              <span v-else>-</span>
            </el-descriptions-item>
            <el-descriptions-item label="置信度">
              <span v-if="task?.confidence !== null">
                {{ (task?.confidence * 100).toFixed(1) }}%
              </span>
              <span v-else>-</span>
            </el-descriptions-item>
            <el-descriptions-item label="重试次数">{{ task?.retry_count || 0 }} / {{ task?.max_retries || 3 }}</el-descriptions-item>
            <el-descriptions-item label="创建时间">{{ formatDate(task?.created_at) }}</el-descriptions-item>
            <el-descriptions-item label="完成时间">{{ formatDate(task?.completed_at) || '-' }}</el-descriptions-item>
          </el-descriptions>
          
          <div style="margin-top: 20px;">
            <el-space wrap>
              <el-button 
                type="primary" 
                @click="processData"
                :disabled="!canProcess"
                :loading="processing"
              >
                <el-icon><SetUp /></el-icon>
                数据预处理
              </el-button>
              <el-button 
                type="success" 
                @click="runInference"
                :disabled="!canInfer"
                :loading="inferencing"
              >
                <el-icon><Cpu /></el-icon>
                模型推理
              </el-button>
              <el-button 
                type="warning" 
                @click="runExplanation"
                :disabled="!canExplain"
                :loading="explaining"
              >
                <el-icon><View /></el-icon>
                结果解释
              </el-button>
              <el-button 
                type="info" 
                @click="retryTask"
                :disabled="!canRetry"
                v-if="task?.status === 'failed'"
              >
                <el-icon><Refresh /></el-icon>
                重试
              </el-button>
            </el-space>
          </div>
        </el-card>
      </el-col>
      
      <el-col :span="16">
        <el-tabs v-model="activeTab">
          <el-tab-pane label="处理日志" name="logs">
            <el-card>
              <div class="feature-list">
                <div v-for="log in logs" :key="log.id" class="log-item">
                  <div style="display: flex; justify-content: space-between; align-items: center;">
                    <div>
                      <el-tag :type="getLogTagType(log.log_level)" size="small" style="margin-right: 8px;">
                        {{ log.log_level }}
                      </el-tag>
                      <span :class="getLogLevelClass(log.log_level)">{{ log.message }}</span>
                    </div>
                    <span style="color: #909399; font-size: 12px;">
                      {{ formatDate(log.created_at) }}
                    </span>
                  </div>
                  <div v-if="log.stage" style="margin-top: 4px; color: #909399; font-size: 12px;">
                    阶段: {{ log.stage }}
                  </div>
                </div>
                <el-empty v-if="logs.length === 0" description="暂无日志" />
              </div>
              
              <div style="margin-top: 16px; text-align: right;">
                <el-pagination
                  v-model:current-page="logPagination.page"
                  v-model:page-size="logPagination.perPage"
                  :page-sizes="[20, 50, 100]"
                  :total="logPagination.total"
                  layout="total, sizes, prev, pager, next"
                  @size-change="fetchLogs"
                  @current-change="fetchLogs"
                />
              </div>
            </el-card>
          </el-tab-pane>
          
          <el-tab-pane label="推理结果" name="results" :disabled="!hasResults">
            <el-card>
              <template #header>
                <span>预测结果</span>
              </template>
              
              <div v-if="inferenceResults">
                <el-row :gutter="20">
                  <el-col :span="8">
                    <el-card class="stat-card">
                      <div class="stat-value" :style="{ color: inferenceResults.prediction_labels[0] === 'Positive' ? '#f56c6c' : '#67c23a' }">
                        {{ inferenceResults.prediction_labels[0] }}
                      </div>
                      <div class="stat-label">预测结果</div>
                    </el-card>
                  </el-col>
                  <el-col :span="8">
                    <el-card class="stat-card">
                      <div class="stat-value" style="color: #409eff;">
                        {{ inferenceResults.sample_count }}
                      </div>
                      <div class="stat-label">样本数</div>
                    </el-card>
                  </el-col>
                  <el-col :span="8">
                    <el-card class="stat-card">
                      <div class="stat-value" style="color: #e6a23c;">
                        {{ (inferenceResults.confidence[0] * 100).toFixed(1) }}%
                      </div>
                      <div class="stat-label">置信度</div>
                    </el-card>
                  </el-col>
                </el-row>
                
                <el-card style="margin-top: 20px;">
                  <template #header>
                    <span>样本统计</span>
                  </template>
                  <el-row :gutter="20">
                    <el-col :span="12">
                      <div style="text-align: center; padding: 20px;">
                        <div style="font-size: 48px; font-weight: bold; color: #67c23a;">
                          {{ inferenceResults.negative_count }}
                        </div>
                        <div style="color: #909399;">阴性样本</div>
                      </div>
                    </el-col>
                    <el-col :span="12">
                      <div style="text-align: center; padding: 20px;">
                        <div style="font-size: 48px; font-weight: bold; color: #f56c6c;">
                          {{ inferenceResults.positive_count }}
                        </div>
                        <div style="color: #909399;">阳性样本</div>
                      </div>
                    </el-col>
                  </el-row>
                </el-card>
              </div>
              
              <el-empty v-else description="暂无推理结果" />
            </el-card>
          </el-tab-pane>
          
          <el-tab-pane label="特征重要性" name="explanation" :disabled="!hasExplanation">
            <el-card>
              <template #header>
                <div style="display: flex; justify-content: space-between; align-items: center;">
                  <span>关键特征贡献分析 ({{ explanation?.method }})</span>
                  <el-tag type="info">{{ explanation?.summary?.top_features_count }} 个关键特征</el-tag>
                </div>
              </template>
              
              <el-row :gutter="20">
                <el-col :span="12">
                  <h4 style="margin-bottom: 16px;">Top 10 特征重要性</h4>
                  <div class="feature-list">
                    <div v-for="(feature, index) in topFeatures" :key="index" class="feature-item">
                      <div style="display: flex; align-items: center;">
                        <el-tag type="primary" size="small" style="margin-right: 12px;">
                          {{ index + 1 }}
                        </el-tag>
                        <span>{{ feature.feature }}</span>
                      </div>
                      <div style="width: 200px;">
                        <div class="progress-bar">
                          <div 
                            class="progress-fill" 
                            :style="{ width: (feature.importance / maxImportance * 100) + '%' }"
                          ></div>
                        </div>
                        <div style="text-align: right; font-size: 12px; color: #909399; margin-top: 4px;">
                          {{ feature.importance.toFixed(4) }}
                        </div>
                      </div>
                    </div>
                  </div>
                </el-col>
                
                <el-col :span="12" v-if="visualizationImage">
                  <h4 style="margin-bottom: 16px;">可视化图表</h4>
                  <el-image 
                    :src="visualizationImage" 
                    fit="contain"
                    style="width: 100%; border-radius: 8px;"
                    :preview-src-list="[visualizationImage]"
                  />
                </el-col>
              </el-row>
            </el-card>
          </el-tab-pane>
        </el-tabs>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api'

const route = useRoute()

const taskId = computed(() => parseInt(route.params.id))

const task = ref(null)
const activeTab = ref('logs')
const processing = ref(false)
const inferencing = ref(false)
const explaining = ref(false)

const logs = ref([])
const logPagination = ref({
  page: 1,
  perPage: 50,
  total: 0
})

const inferenceResults = ref(null)
const explanation = ref(null)
const visualizationImage = ref(null)

const canProcess = computed(() => {
  return task.value && ['pending', 'uploaded', 'failed'].includes(task.value.status)
})

const canInfer = computed(() => {
  return task.value && ['preprocessed', 'completed'].includes(task.value.status)
})

const canExplain = computed(() => {
  return task.value && task.value.status === 'completed'
})

const canRetry = computed(() => {
  return task.value && task.value.status === 'failed' && task.value.retry_count < task.value.max_retries
})

const hasResults = computed(() => {
  return inferenceResults.value !== null
})

const hasExplanation = computed(() => {
  return explanation.value !== null
})

const topFeatures = computed(() => {
  return explanation.value?.top_features?.slice(0, 10) || []
})

const maxImportance = computed(() => {
  if (topFeatures.value.length === 0) return 1
  return Math.max(...topFeatures.value.map(f => f.importance))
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
  if (!dateStr) return ''
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN')
}

const fetchTask = async () => {
  try {
    const response = await api.task.getTask(taskId.value)
    task.value = response.data
  } catch (error) {
    console.error('获取任务失败:', error)
  }
}

const fetchLogs = async () => {
  try {
    const params = {
      page: logPagination.value.page,
      per_page: logPagination.value.perPage
    }
    const response = await api.task.getTaskLogs(taskId.value, params)
    logs.value = response.data.logs || []
    logPagination.value.total = response.data.total || 0
  } catch (error) {
    console.error('获取日志失败:', error)
  }
}

const processData = async () => {
  processing.value = true
  try {
    const response = await api.task.processTask(taskId.value)
    ElMessage.success('数据预处理已启动')
    fetchTask()
    fetchLogs()
  } catch (error) {
    ElMessage.error('预处理启动失败')
  } finally {
    processing.value = false
  }
}

const runInference = async () => {
  inferencing.value = true
  try {
    const response = await api.task.inferTask(taskId.value)
    inferenceResults.value = response.data.results
    ElMessage.success('模型推理完成')
    fetchTask()
    fetchLogs()
  } catch (error) {
    ElMessage.error('推理失败')
  } finally {
    inferencing.value = false
  }
}

const runExplanation = async () => {
  explaining.value = true
  try {
    const response = await api.task.explainTask(taskId.value)
    explanation.value = response.data.explanation
    if (response.data.explanation?.visualization) {
      visualizationImage.value = `data:image/png;base64,${response.data.explanation.visualization.data}`
    }
    ElMessage.success('结果解释分析完成')
    fetchLogs()
  } catch (error) {
    ElMessage.error('解释分析失败')
  } finally {
    explaining.value = false
  }
}

const retryTask = async () => {
  try {
    await api.task.retryTask(taskId.value)
    ElMessage.success('任务已开始重试')
    fetchTask()
    fetchLogs()
  } catch (error) {
    ElMessage.error('重试失败')
  }
}

onMounted(() => {
  fetchTask()
  fetchLogs()
})
</script>
