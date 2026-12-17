<template>
  <div class="account-management">
    <div class="page-header">
      <div>
        <h1>账号管理</h1>
        <p class="subtitle">统一管理 B站、YouTube、抖音、小红书 的多账号授权状态（基于主线 Cookie 实时读取）</p>
      </div>
      <div class="header-actions">
        <el-button type="primary" @click="openAddDialog">添加账号</el-button>
        <el-button @click="loadAccounts" :loading="loading">刷新状态</el-button>
      </div>
    </div>

    <el-card shadow="never">
      <div class="toolbar">
        <el-tabs v-model="activePlatform">
          <el-tab-pane label="全部" name="all" />
          <el-tab-pane label="B站 (Bilibili)" name="bilibili" />
          <el-tab-pane label="YouTube" name="youtube" />
          <el-tab-pane label="抖音" name="douyin" />
          <el-tab-pane label="小红书" name="xiaohongshu" />
        </el-tabs>
        <el-input v-model="keyword" placeholder="搜索账号标识" clearable style="width: 220px" />
      </div>

      <el-table :data="filteredRows" stripe style="width: 100%">
        <el-table-column prop="platform_label" label="平台" width="180" />
        <el-table-column prop="account" label="账号标识" width="180">
          <template #default="{ row }">
            <strong>{{ row.account }}</strong>
          </template>
        </el-table-column>
        <el-table-column label="登录状态" width="130">
          <template #default="{ row }">
            <el-tag :type="row.logged_in ? 'success' : 'info'" effect="light">
              {{ row.logged_in ? '已登录' : '未登录' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="updated_at" label="最近授权时间" width="180">
          <template #default="{ row }">{{ row.updated_at || '—' }}</template>
        </el-table-column>
        <el-table-column prop="cookie_file" label="凭证路径" show-overflow-tooltip />
        <el-table-column label="操作" width="240" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" @click="doLogin(row)">{{ row.logged_in ? '重新登录' : '扫码/登录' }}</el-button>
            <el-button size="small" @click="doCheck(row)">检测</el-button>
            <el-button size="small" type="danger" plain @click="doDelete(row)">移除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="addVisible" title="添加新账号" width="420px">
      <el-form label-width="90px">
        <el-form-item label="平台">
          <el-select v-model="addForm.platform" style="width: 100%">
            <el-option label="B站 (Bilibili)" value="bilibili" />
            <el-option label="YouTube" value="youtube" />
            <el-option label="抖音 (Douyin)" value="douyin" />
            <el-option label="小红书 (Xiaohongshu)" value="xiaohongshu" />
          </el-select>
        </el-form-item>
        <el-form-item label="账号标识">
          <el-input v-model="addForm.account" placeholder="如 studio_main、game2_off" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="addVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmAdd">添加</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import axios from 'axios'
import { ElMessage, ElMessageBox } from 'element-plus'

const API_BASE = '/api'
const loading = ref(false)
const rows = ref([])
const activePlatform = ref('all')
const keyword = ref('')
const addVisible = ref(false)
const addForm = reactive({ platform: 'bilibili', account: '' })

const filteredRows = computed(() =>
  rows.value.filter((r) => {
    if (activePlatform.value !== 'all' && r.platform !== activePlatform.value) return false
    if (keyword.value && !r.account.toLowerCase().includes(keyword.value.toLowerCase())) return false
    return true
  })
)

const loadAccounts = async () => {
  loading.value = true
  try {
    const res = await axios.get(`${API_BASE}/hub/status`)
    rows.value = res.data.data?.account_details || []
  } catch (e) {
    ElMessage.error('获取账号失败：' + (e.response?.data?.msg || e.message))
  } finally {
    loading.value = false
  }
}

const openAddDialog = () => {
  addForm.account = ''
  addVisible.value = true
}

const confirmAdd = async () => {
  const acc = addForm.account.trim()
  if (!/^[A-Za-z0-9_-]{1,32}$/.test(acc)) {
    ElMessage.warning('账号标识仅支持字母、数字、下划线和短横线')
    return
  }
  try {
    await axios.post(`${API_BASE}/hub/account`, { platform: addForm.platform, account: acc })
    addVisible.value = false
    ElMessage.success(`已添加账号 ${acc}`)
    await loadAccounts()
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || e.message)
  }
}

const doLogin = async (row) => {
  try {
    const res = await axios.post(`${API_BASE}/hub/login`, { platform: row.platform, account: row.account })
    ElMessage.success(res.data.msg || '已启动登录窗口，登录完成后点右上角「刷新状态」')
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || e.message)
  }
}

const doCheck = async (row) => {
  try {
    await axios.post(`${API_BASE}/hub/check`, { platform: row.platform, account: row.account })
    ElMessage.info(`已发起 ${row.platform_label} (${row.account}) 登录态检测，可在「多平台一键发布」右侧日志查看详情`)
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || e.message)
  }
}

const doDelete = async (row) => {
  try {
    await ElMessageBox.confirm(`确认从列表移除账号 ${row.platform_label} (${row.account}) 吗？`, '移除账号', { type: 'warning' })
    await axios.delete(`${API_BASE}/hub/account`, { data: { platform: row.platform, account: row.account } })
    ElMessage.success('已移除')
    await loadAccounts()
  } catch {
    // cancelled or error
  }
}

onMounted(loadAccounts)
</script>

<style scoped lang="scss">
.account-management {
  .page-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 16px;
    h1 {
      margin: 0 0 4px 0;
      font-size: 20px;
    }
    .subtitle {
      margin: 0;
      font-size: 13px;
      color: #606266;
    }
  }
  .toolbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;
  }
}
</style>
