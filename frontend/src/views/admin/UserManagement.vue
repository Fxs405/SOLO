<template>
  <div>
    <el-page-header @back="$router.back()" content="用户管理" />
    
    <el-card style="margin-top: 20px;">
      <el-form :inline="true" :model="filters" style="margin-bottom: 16px;">
        <el-form-item label="角色">
          <el-select v-model="filters.role" placeholder="全部角色" clearable @change="fetchUsers">
            <el-option label="管理员" value="admin" />
            <el-option label="普通用户" value="user" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="fetchUsers">
            <el-icon><Search /></el-icon>
            搜索
          </el-button>
        </el-form-item>
      </el-form>
      
      <el-table :data="users" style="width: 100%;" v-loading="loading">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="username" label="用户名" min-width="150">
          <template #default="scope">
            <div style="display: flex; align-items: center;">
              <el-avatar :size="32" style="background-color: #409eff; margin-right: 12px;">
                {{ scope.row.username.charAt(0).toUpperCase() }}
              </el-avatar>
              <span>{{ scope.row.username }}</span>
              <span v-if="scope.row.role === 'admin'" class="admin-badge">管理员</span>
              <span v-else class="user-badge">普通用户</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="email" label="邮箱" min-width="200" />
        <el-table-column prop="is_active" label="状态" width="100">
          <template #default="scope">
            <el-tag :type="scope.row.is_active ? 'success' : 'danger'">
              {{ scope.row.is_active ? '正常' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="scope">
            {{ formatDate(scope.row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="280" fixed="right">
          <template #default="scope">
            <el-button type="primary" link @click="viewUserTasks(scope.row)">
              查看任务
            </el-button>
            <el-button type="warning" link @click="editUser(scope.row)">
              编辑
            </el-button>
            <el-popconfirm
              v-if="!isSelf(scope.row)"
              title="确定要删除此用户吗？"
              @confirm="deleteUser(scope.row)"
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
          @size-change="fetchUsers"
          @current-change="fetchUsers"
        />
      </div>
    </el-card>
    
    <el-dialog v-model="editDialogVisible" title="编辑用户" width="500px">
      <el-form :model="editForm" :rules="editRules" ref="editFormRef" label-width="100px">
        <el-form-item label="用户名">
          <el-input v-model="editForm.username" disabled />
        </el-form-item>
        <el-form-item label="邮箱" prop="email">
          <el-input v-model="editForm.email" />
        </el-form-item>
        <el-form-item label="角色" prop="role">
          <el-radio-group v-model="editForm.role">
            <el-radio value="admin">管理员</el-radio>
            <el-radio value="user">普通用户</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="账户状态" prop="is_active">
          <el-radio-group v-model="editForm.is_active">
            <el-radio :value="true">正常</el-radio>
            <el-radio :value="false">禁用</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveUser" :loading="saving">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/stores/user'
import api from '@/api'

const userStore = useUserStore()

const loading = ref(false)
const users = ref([])
const editDialogVisible = ref(false)
const saving = ref(false)
const editFormRef = ref(null)

const currentUserId = computed(() => userStore.userId)

const filters = reactive({
  role: ''
})

const pagination = reactive({
  page: 1,
  perPage: 20,
  total: 0
})

const editForm = reactive({
  id: null,
  username: '',
  email: '',
  role: 'user',
  is_active: true
})

const editRules = {
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' }
  ]
}

const isSelf = (user) => {
  return user.id === currentUserId.value
}

const formatDate = (dateStr) => {
  if (!dateStr) return '-'
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN')
}

const fetchUsers = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      per_page: pagination.perPage
    }
    if (filters.role) {
      params.role = filters.role
    }
    
    const response = await api.auth.getUsers(params)
    users.value = response.data.users || []
    pagination.total = response.data.total || 0
  } catch (error) {
    console.error('获取用户列表失败:', error)
  } finally {
    loading.value = false
  }
}

const editUser = (user) => {
  editForm.id = user.id
  editForm.username = user.username
  editForm.email = user.email
  editForm.role = user.role
  editForm.is_active = user.is_active
  editDialogVisible.value = true
}

const saveUser = async () => {
  if (!editFormRef.value) return
  
  await editFormRef.value.validate(async (valid) => {
    if (valid) {
      saving.value = true
      try {
        await api.auth.updateUser(editForm.id, {
          email: editForm.email,
          role: editForm.role,
          is_active: editForm.is_active
        })
        ElMessage.success('用户信息已更新')
        editDialogVisible.value = false
        fetchUsers()
      } catch (error) {
        ElMessage.error('更新失败')
      } finally {
        saving.value = false
      }
    }
  })
}

const deleteUser = async (user) => {
  try {
    await api.auth.deleteUser(user.id)
    ElMessage.success('用户已删除')
    fetchUsers()
  } catch (error) {
    ElMessage.error('删除失败')
  }
}

const viewUserTasks = (user) => {
  ElMessage.info(`查看用户 ${user.username} 的任务`)
}

onMounted(() => {
  fetchUsers()
})
</script>
