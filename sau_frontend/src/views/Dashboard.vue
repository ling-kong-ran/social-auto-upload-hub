<template>
  <div class="dashboard">
    <div class="page-header">
      <div>
        <h1>运营概览</h1>
        <p class="subtitle">多平台视频一键分发中心运行状态总览</p>
      </div>
      <el-button @click="loadAll" :loading="loading">刷新</el-button>
    </div>

    <el-row :gutter="16" class="stat-cards">
      <el-col :xs="24" :sm="8">
        <el-card shadow="hover">
          <div class="stat-box">
            <div class="stat-label">已授权账号 / 总账号</div>
            <div class="stat-value">
              <span class="highlight">{{ loggedInCount }}</span> / {{ accountDetails.length }}
            </div>
            <div class="stat-sub">
              <el-tag
                v-for="r in accountDetails"
                :key="`${r.platform}-${r.account}`"
                :type="r.logged_in ? 'success' : 'info'"
                size="small"
                effect="plain"
                style="margin-right: 6px; margin-top: 6px"
              >
                {{ r.platform }}({{ r.account }})
              </el-tag>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="8">
        <el-card shadow="hover">
          <div class="stat-box">
            <div class="stat-label">本地媒体素材</div>
            <div class="stat-value">{{ media.length }}</div>
            <div class="stat-sub">视频 {{ videoCount }} 个 · 封面图 {{ imageCount }} 张 · 项目模板 {{ projects.length }} 个</div>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="8">
        <el-card shadow="hover">
          <div class="stat-box">
            <div class="stat-label">累计发布 / 操作任务</div>
            <div class="stat-value">{{ jobs.length }}</div>
            <div class="stat-sub">成功 {{ successJobs }} · 进行中 {{ runningJobs }} · 失败 {{ failedJobs }}</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="16" class="quick-row">
      <el-col :xs="12" :sm="6" v-for="q in quickLinks" :key="q.path">
        <el-card shadow="hover" class="quick-card" @click="router.push(q.path)">
          <div class="quick-title">{{ q.title }}</div>
          <div class="quick-desc">{{ q.desc }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="never" style="margin-top: 16px">
      <template #header>
        <div class="card-header-flex">
          <span>最近任务记录</span>
          <el-button link type="primary" @click="router.push('/publish-center')">查看全部</el-button>
        </div>
      </template>
      <el-table :data="jobs.slice(0, 6)" stripe style="width: 100%">
        <el-table-column prop="created_at" label="时间" width="100" />
        <el-table-column prop="summary" label="任务" min-width="240" show-overflow-tooltip />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusTag(row.status)" size="small">{{ statusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import axios from 'axios'

const API_BASE = '/api'
const router = useRouter()

const loading = ref(false)
const accountDetails = ref([])
const projects = ref([])
const media = ref([])
const jobs = ref([])

const quickLinks = [
  { path: '/multi-publish', title: '多平台一键发布', desc: 'B站 / YouTube / 抖音 / 小红书同步分发' },
  { path: '/account-management', title: '账号管理', desc: '管理多平台多账号扫码授权状态' },
  { path: '/material-management', title: '素材管理', desc: '预览本地视频与封面图，一键引用' },
  { path: '/publish-center', title: '发布中心', desc: '查看历史发布记录与完整控制台日志' },
]

const loggedInCount = computed(() => accountDetails.value.filter((r) => r.logged_in).length)
const videoCount = computed(() => media.value.filter((m) => m.kind === 'video').length)
const imageCount = computed(() => media.value.filter((m) => m.kind === 'image').length)
const successJobs = computed(() => jobs.value.filter((j) => j.status === 'success').length)
const runningJobs = computed(() => jobs.value.filter((j) => j.status === 'running').length)
const failedJobs = computed(() => jobs.value.filter((j) => j.status === 'failed').length)

const statusTag = (s) => ({ pending: 'info', running: 'warning', success: 'success', failed: 'danger' }[s] || 'info')
const statusText = (s) => ({ pending: '排队中', running: '执行中', success: '成功', failed: '失败' }[s] || s)

const loadAll = async () => {
  loading.value = true
  try {
    const [st, md, jb] = await Promise.all([
      axios.get(`${API_BASE}/hub/status`),
      axios.get(`${API_BASE}/hub/media`),
      axios.get(`${API_BASE}/hub/jobs`),
    ])
    accountDetails.value = st.data.data?.account_details || []
    projects.value = st.data.data?.projects || []
    media.value = md.data.data || []
    jobs.value = jb.data.data || []
  } finally {
    loading.value = false
  }
}

onMounted(loadAll)
</script>

<style scoped lang="scss">
.dashboard {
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
  .stat-cards {
    margin-bottom: 16px;
  }
  .stat-box {
    min-height: 92px;
    .stat-label {
      font-size: 13px;
      color: #909399;
      margin-bottom: 6px;
    }
    .stat-value {
      font-size: 28px;
      font-weight: 700;
      color: #303133;
      margin-bottom: 6px;
      .highlight {
        color: #67c23a;
      }
    }
    .stat-sub {
      font-size: 12px;
      color: #606266;
    }
  }
  .quick-card {
    cursor: pointer;
    .quick-title {
      font-size: 15px;
      font-weight: 600;
      margin-bottom: 4px;
    }
    .quick-desc {
      font-size: 12px;
      color: #606266;
    }
  }
  .card-header-flex {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
}
</style>
