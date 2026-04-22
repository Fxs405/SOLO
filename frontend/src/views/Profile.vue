<template>
  <div>
    <el-page-header @back="$router.back()" content="个人中心" />
    
    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="8">
        <el-card>
          <div style="text-align: center; padding: 20px;">
            <el-avatar :size="100" style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);">
              <span style="font-size: 36px;">{{ username.charAt(0).toUpperCase() }}</span>
            </el-avatar>
            <h2 style="margin-top: 16px; margin-bottom: 8px;">{{ username }}</h2>
            <p style="color: #909399;">{{ email }}</p>
            <el-tag :type="isAdmin ? 'danger' : 'primary'" style="margin-top: 12px;">
              {{ isAdmin ? '管理员' : '普通用户' }}
            </el-tag>
          </div>
          
          <el-divider />
          
          <el-descriptions :column="1" border size="small">
            <el-descriptions-item label="用户ID">{{ userInfo?.id }}</el-descriptions-item>
            <el-descriptions-item label="创建时间">{{ formatDate(userInfo?.created_at) }}</el-descriptions-item>
            <el-descriptions-item label="更新时间">{{ formatDate(userInfo?.updated_at) }}</el-descriptions-item>
            <el-descriptions-item label="账户状态">
              <el-tag :type="userInfo?.is_active ? 'success' : 'danger'">
                {{ userInfo?.is_active ? '正常' : '禁用' }}
              </el-tag>
            </el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>
      
      <el-col :span="16">
        <el-tabs v-model="activeTab">
          <el-tab-pane label="基本信息" name="info">
            <el-card>
              <template #header>
                <span>修改基本信息</span>
              </template>
              
              <el-form :model="infoForm" :rules="infoRules" ref="infoFormRef" label-width="100px" style="max-width: 500px;">
                <el-form-item label="用户名" prop="username">
                  <el-input v-model="infoForm.username" disabled />
                </el-form-item>
                
                <el-form-item label="邮箱" prop="email">
                  <el-input v-model="infoForm.email" placeholder="请输入邮箱" />
                </el-form-item>
                
                <el-form-item>
                  <el-button type="primary" @click="updateInfo" :loading="infoLoading">
                    保存修改
                  </el-button>
                </el-form-item>
              </el-form>
            </el-card>
          </el-tab-pane>
          
          <el-tab-pane label="修改密码" name="password">
            <el-card>
              <template #header>
                <span>修改登录密码</span>
              </template>
              
              <el-form :model="passwordForm" :rules="passwordRules" ref="passwordFormRef" label-width="120px" style="max-width: 500px;">
                <el-form-item label="当前密码" prop="currentPassword">
                  <el-input
                    v-model="passwordForm.currentPassword"
                    type="password"
                    placeholder="请输入当前密码"
                    show-password
                  />
                </el-form-item>
                
                <el-form-item label="新密码" prop="newPassword">
                  <el-input
                    v-model="passwordForm.newPassword"
                    type="password"
                    placeholder="请输入新密码（至少6个字符）"
                    show-password
                  />
                </el-form-item>
                
                <el-form-item label="确认新密码" prop="confirmPassword">
                  <el-input
                    v-model="passwordForm.confirmPassword"
                    type="password"
                    placeholder="请再次输入新密码"
                    show-password
                  />
                </el-form-item>
                
                <el-form-item>
                  <el-button type="primary" @click="updatePassword" :loading="passwordLoading">
                    修改密码
                  </el-button>
                </el-form-item>
              </el-form>
            </el-card>
          </el-tab-pane>
          
          <el-tab-pane label="API令牌" name="token">
            <el-card>
              <template #header>
                <div style="display: flex; justify-content: space-between; align-items: center;">
                  <span>访问令牌信息</span>
                  <el-button type="primary" link @click="copyToken">
                    <el-icon><CopyDocument /></el-icon>
                    复制令牌
                  </el-button>
                </div>
              </template>
              
              <el-alert
                title="安全提示"
                type="warning"
                :closable="false"
                style="margin-bottom: 16px;"
              >
                <template #default>
                  <p>您的API访问令牌已显示。请妥善保管，不要泄露给他人。</p>
                  <p>如果怀疑令牌已泄露，请通过"退出登录"来使令牌失效。</p>
                </template>
              </el-alert>
              
              <el-form label-width="100px">
                <el-form-item label="访问令牌">
                  <el-input
                    :value="maskedToken"
                    disabled
                    type="textarea"
                    :rows="3"
                  />
                </el-form-item>
                
                <el-form-item label="令牌类型">
                  <el-tag type="primary">Bearer</el-tag>
                </el-form-item>
              </el-form>
            </el-card>
          </el-tab-pane>
        </el-tabs>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useUserStore } from '@/stores/user'
import { ElMessage } from 'element-plus'
import api from '@/api'

const userStore = useUserStore()

const activeTab = ref('info')
const infoFormRef = ref(null)
const passwordFormRef = ref(null)
const infoLoading = ref(false)
const passwordLoading = ref(false)

const username = computed(() => userStore.username)
const email = computed(() => userStore.email)
const isAdmin = computed(() => userStore.isAdmin)
const userInfo = computed(() => userStore.userInfo)

const maskedToken = computed(() => {
  const token = userStore.token
  if (!token) return 'N/A'
  if (token.length <= 20) return '*'.repeat(token.length)
  return token.substring(0, 10) + '...' + token.substring(token.length - 10)
})

const infoForm = reactive({
  username: '',
  email: ''
})

const passwordForm = reactive({
  currentPassword: '',
  newPassword: '',
  confirmPassword: ''
})

const infoRules = {
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' }
  ]
}

const validateConfirmPassword = (rule, value, callback) => {
  if (value !== passwordForm.newPassword) {
    callback(new Error('两次输入的新密码不一致'))
  } else {
    callback()
  }
}

const passwordRules = {
  currentPassword: [
    { required: true, message: '请输入当前密码', trigger: 'blur' }
  ],
  newPassword: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '密码长度至少为6个字符', trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, message: '请确认新密码', trigger: 'blur' },
    { validator: validateConfirmPassword, trigger: 'blur' }
  ]
}

const formatDate = (dateStr) => {
  if (!dateStr) return '-'
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN')
}

const loadUserInfo = () => {
  infoForm.username = userInfo.value?.username || ''
  infoForm.email = userInfo.value?.email || ''
}

const updateInfo = async () => {
  if (!infoFormRef.value) return
  
  await infoFormRef.value.validate(async (valid) => {
    if (valid) {
      infoLoading.value = true
      const success = await userStore.updateProfile({
        email: infoForm.email
      })
      infoLoading.value = false
    }
  })
}

const updatePassword = async () => {
  if (!passwordFormRef.value) return
  
  await passwordFormRef.value.validate(async (valid) => {
    if (valid) {
      passwordLoading.value = true
      try {
        await userStore.updateProfile({
          password: passwordForm.newPassword
        })
        passwordForm.currentPassword = ''
        passwordForm.newPassword = ''
        passwordForm.confirmPassword = ''
        ElMessage.success('密码修改成功')
      } catch (error) {
        ElMessage.error('密码修改失败')
      } finally {
        passwordLoading.value = false
      }
    }
  })
}

const copyToken = async () => {
  try {
    await navigator.clipboard.writeText(userStore.token)
    ElMessage.success('令牌已复制到剪贴板')
  } catch (error) {
    ElMessage.error('复制失败，请手动复制')
  }
}

onMounted(() => {
  loadUserInfo()
})
</script>
