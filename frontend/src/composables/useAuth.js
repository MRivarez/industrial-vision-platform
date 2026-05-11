import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'

const ROLE_LABELS = {
  admin: '系统管理员',
  auditor: '质检审计员',
  operator: '产线业务员',
}

export function useAuth() {
  const router = useRouter()

  const currentUsername = computed(() => localStorage.getItem('username') || '')
  const currentRole = computed(() => localStorage.getItem('role') || '')
  const roleLabel = computed(() => ROLE_LABELS[currentRole.value] || currentRole.value)

  const handleLogout = async () => {
    try {
      await ElMessageBox.confirm('确定要退出登录吗？', '退出确认', {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      })
      localStorage.removeItem('token')
      localStorage.removeItem('username')
      localStorage.removeItem('role')
      router.push('/login')
    } catch {
      // 用户取消
    }
  }

  return { currentUsername, currentRole, roleLabel, handleLogout }
}
