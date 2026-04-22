<template>
  <div class="layout-container">
    <header class="layout-header">
      <div class="logo">
        <el-icon :size="28"><DataAnalysis /></el-icon>
        <span>SOLO</span>
        <span style="font-size: 14px; font-weight: normal; opacity: 0.8;">多组学智能诊断系统</span>
      </div>
      <div class="user-info">
        <el-badge :value="3" v-if="isAdmin">
          <el-icon :size="20" style="cursor: pointer;"><Bell /></el-icon>
        </el-badge>
        <el-dropdown @command="handleCommand">
          <span class="user-dropdown">
            <el-avatar :size="32" style="background-color: #409eff;">
              {{ username.charAt(0).toUpperCase() }}
            </el-avatar>
            <span style="margin-left: 8px;">{{ username }}</span>
            <span v-if="isAdmin" class="admin-badge">管理员</span>
            <el-icon style="margin-left: 4px;"><ArrowDown /></el-icon>
          </span>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="profile">
                <el-icon><User /></el-icon>
                个人中心
              </el-dropdown-item>
              <el-dropdown-item command="admin" v-if="isAdmin">
                <el-icon><Setting /></el-icon>
                管理后台
              </el-dropdown-item>
              <el-dropdown-item divided command="logout">
                <el-icon><SwitchButton /></el-icon>
                退出登录
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </header>
    <div class="layout-main">
      <aside class="layout-aside">
        <el-menu
          :default-active="activeMenu"
          background-color="#304156"
          text-color="#bfcbd9"
          active-text-color="#409eff"
          :router="true"
        >
          <template v-if="!isAdminView">
            <el-menu-item index="/dashboard">
              <el-icon><DataLine /></el-icon>
              <span>仪表盘</span>
            </el-menu-item>
            <el-menu-item index="/tasks">
              <el-icon><List /></el-icon>
              <span>任务管理</span>
            </el-menu-item>
            <el-menu-item index="/tasks/create">
              <el-icon><Plus /></el-icon>
              <span>创建任务</span>
            </el-menu-item>
          </template>
          <template v-else>
            <el-menu-item index="/admin/dashboard">
              <el-icon><Monitor /></el-icon>
              <span>系统概览</span>
            </el-menu-item>
            <el-menu-item index="/admin/users">
              <el-icon><UserFilled /></el-icon>
              <span>用户管理</span>
            </el-menu-item>
            <el-menu-item index="/admin/tasks">
              <el-icon><DocumentChecked /></el-icon>
              <span>任务管理</span>
            </el-menu-item>
            <el-menu-item index="/admin/logs">
              <el-icon><Reading /></el-icon>
              <span>系统日志</span>
            </el-menu-item>
            <el-menu-item index="/admin/settings">
              <el-icon><Setting /></el-icon>
              <span>系统设置</span>
            </el-menu-item>
          </template>
          <el-menu-item index="/profile">
            <el-icon><User /></el-icon>
            <span>个人中心</span>
          </el-menu-item>
        </el-menu>
      </aside>
      <main class="layout-content">
        <router-view />
      </main>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const username = computed(() => userStore.username)
const isAdmin = computed(() => userStore.isAdmin)

const isAdminView = computed(() => route.path.startsWith('/admin'))

const activeMenu = computed(() => route.path)

const handleCommand = (command) => {
  switch (command) {
    case 'profile':
      router.push('/profile')
      break
    case 'admin':
      router.push('/admin/dashboard')
      break
    case 'logout':
      userStore.logout()
      router.push('/login')
      break
  }
}
</script>
