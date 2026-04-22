<template>
  <div class="login-container">
    <el-card class="login-card" shadow="never">
      <div class="login-title">
        <div style="display: flex; align-items: center; justify-content: center; gap: 12px; margin-bottom: 16px;">
          <el-avatar :size="64" style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);">
            <el-icon :size="36"><DataAnalysis /></el-icon>
          </el-avatar>
        </div>
        <h1>SOLO</h1>
        <p>多组学智能诊断系统</p>
      </div>
      
      <el-form :model="form" :rules="rules" ref="formRef" label-position="top">
        <el-form-item label="用户名" prop="username">
          <el-input
            v-model="form.username"
            placeholder="请输入用户名"
            :prefix-icon="User"
            size="large"
          />
        </el-form-item>
        
        <el-form-item label="密码" prop="password">
          <el-input
            v-model="form.password"
            type="password"
            placeholder="请输入密码"
            :prefix-icon="Lock"
            size="large"
            show-password
            @keyup.enter="handleLogin"
          />
        </el-form-item>
        
        <el-form-item>
          <el-checkbox v-model="rememberMe">记住我</el-checkbox>
        </el-form-item>
        
        <el-form-item>
          <el-button
            type="primary"
            size="large"
            :loading="loading"
            @click="handleLogin"
            style="width: 100%;"
          >
            登录
          </el-button>
        </el-form-item>
      </el-form>
      
      <div style="text-align: center; margin-top: 24px;">
        <span style="color: #909399;">还没有账户？</span>
        <el-button type="text" @click="$router.push('/register')">立即注册</el-button>
      </div>
      
      <el-divider />
      
      <div style="color: #909399; font-size: 12px; text-align: center;">
        <p>默认管理员账户: admin / admin123</p>
        <p>请在首次登录后修改密码</p>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()

const formRef = ref(null)
const loading = ref(false)
const rememberMe = ref(false)

const form = reactive({
  username: '',
  password: ''
})

const rules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' }
  ]
}

const handleLogin = async () => {
  if (!formRef.value) return
  
  await formRef.value.validate(async (valid) => {
    if (valid) {
      loading.value = true
      const success = await userStore.login(form)
      loading.value = false
      
      if (success) {
        if (userStore.isAdmin) {
          router.push('/admin/dashboard')
        } else {
          router.push('/dashboard')
        }
      }
    }
  })
}
</script>
