<template>
  <div class="publish-center">
    <div class="page-header">
      <div>
        <h1>发布中心 / 任务记录</h1>
        <p class="subtitle">查看所有多平台发布、登录与检测任务历史和完整执行日志</p>
      </div>
      <div class="header-actions">
        <el-button type="primary" @click="router.push('/multi-publish')">新建多平台发布</el-button>
        <el-button @click="loadJobs" :loading="loading">刷新</el-button>
      </div>
    </div>

    <el-card shadow="never">
      <div class="toolbar">
        <el-tabs v-model="kindFilter">
          <el-tab-pane :label="`全部任务 (${jobs.length})`" name="all" />
          <el-tab-pane :label="`视频发布 (${publishCount})`" name="publish" />
          <el-tab-pane :label="`登录/检测 (${authCount})`" name="auth" />
        </el-tabs>
        <el-select v-model="statusFilter" style="width: 150px">
          <el-option label="全部状态" value="all" />
          <el-option label="执行中" value="running" />
          <el-option label="成功" value="success" />
          <el-option label="失败" value="failed" />
        </el-select>
      </div>

      <el-table :data="filteredJobs" stripe style="width: 100%">
        <el-table-column prop="created_at" label="时间" width="100" />
        <el-table-column prop="summary" label="任务说明" min-width="240" show-overflow-tooltip />
        <el-table-column label="平台进度" min-width="220">
          <template #default="{ row }">
            <el-tag
              v-for="(s, idx) in (row.steps || [])"
              :key="idx"
              :type="statusTag(s.status)"
              size="small"
              effect="plain"
              style="margin-right: 6px; margin-bottom: 4px"
            >
              {{ s.platform }}({{ s.account }}): {{ statusText(s.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="总状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusTag(row.status)" size="small">{{ statusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="openLog(row)">查看日志</el-button>
            <el-button v-if="row.status === 'running'" size="small" type="danger" plain @click="stopJob(row)">停止</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="logVisible" :title="activeJob?.summary || '任务日志'" width="760px">
      <pre class="log-console">{{ (activeJob?.logs || []).join('\n') || '暂无日志' }}</pre>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import axios from 'axios'
import { ElMessage } from 'element-plus'

const API_BASE = '/api'
const router = useRouter()

const loading = ref(false)
const jobs = ref([])
const kindFilter = ref('all')
const statusFilter = ref('all')
const logVisible = ref(false)
const activeJob = ref(null)

const statusTag = (s) => ({ pending: 'info', running: 'warning', success: 'success', failed: 'danger' }[s] || 'info')
const statusText = (s) => ({ pending: '排队中', running: '执行中', success: '成功', failed: '失败' }[s] || s)

const publishCount = computed(() => jobs.value.filter((j) => j.kind === 'publish').length)
const authCount = computed(() => jobs.value.filter((j) => j.kind !== 'publish').length)
const filteredJobs = computed(() =>
  jobs.value.filter((j) => {
    if (kindFilter.value === 'publish' && j.kind !== 'publish') return false
    if (kindFilter.value === 'auth' && j.kind === 'publish') return false
    if (statusFilter.value !== 'all' && j.status !== statusFilter.value) return false
    return true
  })
)

const loadJobs = async () => {
  loading.value = true
  try {
    const res = await axios.get(`${API_BASE}/hub/jobs`)
    jobs.value = res.data.data || []
  } catch (e) {
    ElMessage.error('加载任务失败：' + (e.response?.data?.msg || e.message))
  } finally {
    loading.value = false
  }
}

const openLog = (row) => {
  activeJob.value = row
  logVisible.value = true
}

const stopJob = async (row) => {
  try {
    await axios.post(`${API_BASE}/hub/jobs/${row.id}/stop`)
    ElMessage.warning('已停止任务')
    loadJobs()
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || e.message)
  }
}

onMounted(loadJobs)
</script>

<style scoped lang="scss">
.publish-center {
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
    .header-actions {
      display: flex;
      gap: 8px;
    }
  }
  .toolbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;
  }
  .log-console {
    background: #111827;
    color: #e5e7eb;
    padding: 12px;
    border-radius: 6px;
    max-height: 460px;
    overflow-y: auto;
    font-family: Consolas, Monaco, monospace;
    font-size: 12px;
    line-height: 1.5;
    white-space: pre-wrap;
    word-break: break-all;
    margin: 0;
  }
}
</style>
