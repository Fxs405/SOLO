<template>
  <div>
    <el-page-header @back="$router.back()" content="系统设置" />
    
    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="18" :offset="3">
        <el-card>
          <template #header>
            <span style="font-weight: 500; font-size: 16px;">基本设置</span>
          </template>
          
          <el-descriptions :column="1" border style="margin-bottom: 24px;">
            <el-descriptions-item label="系统名称">
              SOLO - 多组学智能诊断系统
            </el-descriptions-item>
            <el-descriptions-item label="版本">
              1.0.0
            </el-descriptions-item>
            <el-descriptions-item label="开发状态">
              <el-tag type="primary">开发中</el-tag>
            </el-descriptions-item>
          </el-descriptions>
        </el-card>
        
        <el-card style="margin-top: 20px;">
          <template #header>
            <span style="font-weight: 500; font-size: 16px;">文件上传设置</span>
          </template>
          
          <el-form :model="uploadSettings" label-width="150px" style="max-width: 600px;">
            <el-form-item label="最大文件大小">
              <el-select v-model="uploadSettings.maxSize" style="width: 200px;">
                <el-option label="50 MB" :value="52428800" />
                <el-option label="100 MB" :value="104857600" />
                <el-option label="200 MB" :value="209715200" />
                <el-option label="500 MB" :value="524288000" />
              </el-select>
            </el-form-item>
            
            <el-form-item label="允许的文件格式">
              <el-checkbox-group v-model="uploadSettings.allowedTypes">
                <el-checkbox label="csv">CSV</el-checkbox>
                <el-checkbox label="tsv">TSV</el-checkbox>
                <el-checkbox label="txt">TXT</el-checkbox>
                <el-checkbox label="json">JSON</el-checkbox>
              </el-checkbox-group>
            </el-form-item>
            
            <el-form-item>
              <el-button type="primary">保存设置</el-button>
            </el-form-item>
          </el-form>
        </el-card>
        
        <el-card style="margin-top: 20px;">
          <template #header>
            <span style="font-weight: 500; font-size: 16px;">模型推理设置</span>
          </template>
          
          <el-form :model="inferenceSettings" label-width="150px" style="max-width: 600px;">
            <el-form-item label="默认批处理大小">
              <el-input-number v-model="inferenceSettings.batchSize" :min="1" :max="256" />
            </el-form-item>
            
            <el-form-item label="使用GPU加速">
              <el-switch v-model="inferenceSettings.useGPU" />
            </el-form-item>
            
            <el-form-item label="解释方法">
              <el-radio-group v-model="inferenceSettings.explanationMethod">
                <el-radio value="auto">自动选择</el-radio>
                <el-radio value="shap">SHAP</el-radio>
                <el-radio value="attention">Attention</el-radio>
              </el-radio-group>
            </el-form-item>
            
            <el-form-item>
              <el-button type="primary">保存设置</el-button>
            </el-form-item>
          </el-form>
        </el-card>
        
        <el-card style="margin-top: 20px;">
          <template #header>
            <span style="font-weight: 500; font-size: 16px;">日志设置</span>
          </template>
          
          <el-form :model="logSettings" label-width="150px" style="max-width: 600px;">
            <el-form-item label="日志级别">
              <el-select v-model="logSettings.level" style="width: 200px;">
                <el-option label="DEBUG" value="DEBUG" />
                <el-option label="INFO" value="INFO" />
                <el-option label="WARNING" value="WARNING" />
                <el-option label="ERROR" value="ERROR" />
              </el-select>
            </el-form-item>
            
            <el-form-item label="日志保留天数">
              <el-input-number v-model="logSettings.retentionDays" :min="7" :max="365" />
              <span style="margin-left: 8px; color: #909399;">天</span>
            </el-form-item>
            
            <el-form-item label="自动清理">
              <el-switch v-model="logSettings.autoCleanup" />
            </el-form-item>
            
            <el-form-item>
              <el-button type="primary">保存设置</el-button>
            </el-form-item>
          </el-form>
        </el-card>
        
        <el-card style="margin-top: 20px;">
          <template #header>
            <span style="font-weight: 500; font-size: 16px;">AI Agent 设置</span>
          </template>
          
          <el-form :model="agentSettings" label-width="150px" style="max-width: 600px;">
            <el-form-item label="决策模式">
              <el-radio-group v-model="agentSettings.decisionMode">
                <el-radio value="rule">规则引擎</el-radio>
                <el-radio value="llm">LLM 智能决策</el-radio>
                <el-radio value="hybrid">混合模式</el-radio>
              </el-radio-group>
            </el-form-item>
            
            <el-form-item label="最大重试次数">
              <el-input-number v-model="agentSettings.maxRetries" :min="1" :max="10" />
            </el-form-item>
            
            <el-form-item label="置信度阈值">
              <el-slider v-model="agentSettings.confidenceThreshold" :min="0" :max="1" :step="0.1" show-input />
            </el-form-item>
            
            <el-form-item>
              <el-button type="primary">保存设置</el-button>
            </el-form-item>
          </el-form>
        </el-card>
        
        <el-card style="margin-top: 20px;">
          <template #header>
            <span style="font-weight: 500; font-size: 16px;">危险操作</span>
          </template>
          
          <el-alert
            title="危险操作提示"
            type="warning"
            :closable="false"
            style="margin-bottom: 16px;"
          >
            以下操作可能会影响系统正常运行，请谨慎操作。
          </el-alert>
          
          <el-space wrap>
            <el-popconfirm
              title="确定要初始化管理员账户吗？"
              @confirm="initAdmin"
            >
              <template #reference>
                <el-button type="warning">
                  初始化管理员账户
                </el-button>
              </template>
            </el-popconfirm>
            
            <el-popconfirm
              title="确定要清理所有临时文件吗？"
              @confirm="cleanupTemp"
            >
              <template #reference>
                <el-button type="danger">
                  清理临时文件
                </el-button>
              </template>
            </el-popconfirm>
          </el-space>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { reactive } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api'

const uploadSettings = reactive({
  maxSize: 104857600,
  allowedTypes: ['csv', 'tsv', 'txt', 'json']
})

const inferenceSettings = reactive({
  batchSize: 32,
  useGPU: false,
  explanationMethod: 'auto'
})

const logSettings = reactive({
  level: 'INFO',
  retentionDays: 30,
  autoCleanup: true
})

const agentSettings = reactive({
  decisionMode: 'rule',
  maxRetries: 3,
  confidenceThreshold: 0.8
})

const initAdmin = async () => {
  try {
    const response = await api.auth.initAdmin()
    ElMessage.success('管理员账户初始化成功')
    console.log('管理员账户信息:', response.data)
  } catch (error) {
    const message = error.response?.data?.error || '操作失败'
    ElMessage.error(message)
  }
}

const cleanupTemp = () => {
  ElMessage.info('临时文件清理功能开发中')
}
</script>
