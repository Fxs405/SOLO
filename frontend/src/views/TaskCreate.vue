<template>
  <div>
    <el-page-header @back="$router.back()" content="创建任务" />
    
    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="16" :offset="4">
        <el-card>
          <el-steps :active="currentStep" align-center>
            <el-step title="基本信息" />
            <el-step title="上传数据" />
            <el-step title="开始处理" />
          </el-steps>
          
          <div style="margin-top: 40px;">
            <div v-show="currentStep === 0">
              <el-form :model="taskForm" :rules="rules" ref="formRef" label-width="100px">
                <el-form-item label="任务名称" prop="task_name">
                  <el-input 
                    v-model="taskForm.task_name" 
                    placeholder="请输入任务名称"
                    size="large"
                  />
                </el-form-item>
                
                <el-form-item label="任务描述">
                  <el-input
                    v-model="taskForm.description"
                    type="textarea"
                    :rows="4"
                    placeholder="请输入任务描述（可选）"
                  />
                </el-form-item>
                
                <el-form-item label="数据类型" prop="data_type">
                  <el-radio-group v-model="taskForm.data_type" size="large">
                    <el-radio value="gene_expression">
                      <el-icon style="margin-right: 8px;"><TrendCharts /></el-icon>
                      基因表达
                    </el-radio>
                    <el-radio value="methylation">
                      <el-icon style="margin-right: 8px;"><Connection /></el-icon>
                      甲基化
                    </el-radio>
                    <el-radio value="cnv">
                      <el-icon style="margin-right: 8px;"><CopyDocument /></el-icon>
                      CNV
                    </el-radio>
                  </el-radio-group>
                </el-form-item>
                
                <el-form-item>
                  <el-button type="primary" size="large" @click="goToUpload" :loading="creatingTask">
                    下一步
                    <el-icon><ArrowRight /></el-icon>
                  </el-button>
                </el-form-item>
              </el-form>
            </div>
            
            <div v-show="currentStep === 1">
              <el-upload
                class="upload-dragger"
                drag
                :auto-upload="false"
                :on-change="handleFileChange"
                :file-list="fileList"
                :limit="1"
                accept=".csv,.tsv,.txt,.json"
              >
                <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
                <div class="el-upload__text">
                  将文件拖到此处，或<em>点击上传</em>
                </div>
                <template #tip>
                  <div class="el-upload__tip">
                    支持 CSV、TSV、TXT、JSON 格式，最大 100MB
                  </div>
                  <div class="el-upload__tip">
                    <el-tag type="info" size="small" style="margin-right: 8px;">
                      基因表达数据
                    </el-tag>
                    <el-tag type="info" size="small" style="margin-right: 8px;">
                      甲基化数据
                    </el-tag>
                    <el-tag type="info" size="small">
                      CNV数据
                    </el-tag>
                  </div>
                </template>
              </el-upload>
              
              <div v-if="fileList.length > 0" style="margin-top: 20px; padding: 16px; background-color: #f5f7fa; border-radius: 8px;">
                <div style="display: flex; align-items: center; justify-content: space-between;">
                  <div style="display: flex; align-items: center;">
                    <el-icon :size="32" color="#409eff"><Document /></el-icon>
                    <div style="margin-left: 12px;">
                      <div style="font-weight: 500;">{{ fileList[0].name }}</div>
                      <div style="color: #909399; font-size: 12px;">
                        {{ formatFileSize(fileList[0].size) }}
                      </div>
                    </div>
                  </div>
                  <el-button type="danger" link @click="clearFile">移除</el-button>
                </div>
                
                <div v-if="uploadProgress > 0" style="margin-top: 16px;">
                  <div style="display: flex; justify-content: space-between; margin-bottom: 8px; font-size: 12px;">
                    <span>上传进度</span>
                    <span>{{ uploadProgress }}%</span>
                  </div>
                  <div class="progress-bar">
                    <div class="progress-fill" :style="{ width: uploadProgress + '%' }"></div>
                  </div>
                </div>
              </div>
              
              <div style="margin-top: 24px; display: flex; gap: 12px;">
                <el-button size="large" @click="currentStep = 0">
                  <el-icon><ArrowLeft /></el-icon>
                  上一步
                </el-button>
                <el-button 
                  type="primary" 
                  size="large" 
                  @click="uploadFile" 
                  :disabled="fileList.length === 0 || uploading"
                  :loading="uploading"
                >
                  上传文件
                </el-button>
              </div>
            </div>
            
            <div v-show="currentStep === 2">
              <el-empty description="任务已创建" :image-size="100">
                <template #image>
                  <el-icon :size="100" color="#67c23a"><CircleCheck /></el-icon>
                </template>
              </el-empty>
              
              <div style="text-align: center; margin-top: 20px;">
                <h3>下一步操作</h3>
                <p style="color: #909399; margin-top: 12px;">
                  您可以立即开始数据处理，或稍后在任务详情中操作
                </p>
                
                <div style="margin-top: 24px; display: flex; justify-content: center; gap: 16px;">
                  <el-button size="large" @click="$router.push('/tasks')">
                    查看任务列表
                  </el-button>
                  <el-button type="primary" size="large" @click="goToDetail">
                    查看任务详情
                  </el-button>
                </div>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '@/api'

const router = useRouter()

const formRef = ref(null)
const currentStep = ref(0)
const creatingTask = ref(false)
const uploading = ref(false)
const uploadProgress = ref(0)
const fileList = ref([])
const createdTaskId = ref(null)

const taskForm = reactive({
  task_name: '',
  description: '',
  data_type: 'gene_expression'
})

const rules = {
  task_name: [
    { required: true, message: '请输入任务名称', trigger: 'blur' },
    { min: 2, max: 100, message: '任务名称长度为2-100个字符', trigger: 'blur' }
  ],
  data_type: [
    { required: true, message: '请选择数据类型', trigger: 'change' }
  ]
}

const formatFileSize = (bytes) => {
  if (bytes === 0) return '0 Bytes'
  const k = 1024
  const sizes = ['Bytes', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}

const handleFileChange = (file, files) => {
  fileList.value = files.slice(-1)
}

const clearFile = () => {
  fileList.value = []
  uploadProgress.value = 0
}

const goToUpload = async () => {
  if (!formRef.value) return
  
  await formRef.value.validate(async (valid) => {
    if (valid) {
      creatingTask.value = true
      try {
        const response = await api.task.createTask({
          task_name: taskForm.task_name,
          description: taskForm.description
        })
        createdTaskId.value = response.data.task.id
        currentStep.value = 1
        ElMessage.success('任务创建成功')
      } catch (error) {
        ElMessage.error('创建任务失败')
      } finally {
        creatingTask.value = false
      }
    }
  })
}

const uploadFile = async () => {
  if (fileList.value.length === 0 || !createdTaskId.value) return
  
  uploading.value = true
  uploadProgress.value = 0
  
  const formData = new FormData()
  formData.append('file', fileList.value[0].raw)
  formData.append('data_type', taskForm.data_type)
  
  try {
    const response = await api.task.uploadData(
      createdTaskId.value,
      formData,
      (progressEvent) => {
        uploadProgress.value = Math.round((progressEvent.loaded * 100) / progressEvent.total)
      }
    )
    currentStep.value = 2
    ElMessage.success('文件上传成功')
  } catch (error) {
    ElMessage.error('上传失败')
  } finally {
    uploading.value = false
  }
}

const goToDetail = () => {
  if (createdTaskId.value) {
    router.push(`/tasks/${createdTaskId.value}`)
  }
}
</script>
