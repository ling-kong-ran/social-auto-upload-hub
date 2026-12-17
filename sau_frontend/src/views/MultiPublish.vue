<template>
  <div class="multi-publish">
    <!-- 顶部项目模板管理栏 -->
    <div class="page-header">
      <div>
        <h2>多平台视频一键分发中心</h2>
        <p class="subtitle">通用多项目 / 多账号矩阵发布引擎（支持 B站、YouTube、抖音、小红书）</p>
      </div>
      <div class="project-bar">
        <el-select
          v-model="selectedProjectId"
          placeholder="选择游戏/项目模板"
          style="width: 220px"
          @change="onProjectChange"
        >
          <el-option v-for="proj in projects" :key="proj.id" :label="proj.name" :value="proj.id" />
        </el-select>
        <el-button type="primary" plain @click="openNewProjectDialog">新建项目</el-button>
        <el-button type="success" plain @click="saveCurrentProject">保存当前为模板</el-button>
        <el-button v-if="projects.length > 1" type="danger" plain @click="deleteCurrentProject">删除项目</el-button>
        <el-button @click="loadStatus">刷新</el-button>
      </div>
    </div>

    <!-- 1. 四平台多账号卡片 -->
    <el-row :gutter="16" class="platform-cards">
      <el-col :xs="24" :sm="12" :lg="6" v-for="p in platformList" :key="p.key">
        <el-card shadow="hover" :class="['platform-card', { active: forms[p.key].enabled }]">
          <div class="card-top">
            <el-checkbox v-model="forms[p.key].enabled" size="large">
              <span class="platform-title">{{ p.name }}</span>
            </el-checkbox>
            <el-tag :type="isAccountLoggedIn(p.key, forms[p.key].account) ? 'success' : 'info'" size="small" effect="light">
              {{ isAccountLoggedIn(p.key, forms[p.key].account) ? '已登录' : '未登录' }}
            </el-tag>
          </div>
          <div class="account-row">
            <el-select
              v-model="forms[p.key].account"
              size="small"
              filterable
              allow-create
              default-first-option
              placeholder="选择或新建账号"
              style="flex: 1"
            >
              <el-option v-for="acc in (accountsMap[p.key] || ['main'])" :key="acc" :label="acc" :value="acc" />
            </el-select>
            <el-button size="small" @click="addAccountPrompt(p.key)">+账号</el-button>
          </div>
          <div class="card-btns">
            <el-button size="small" type="primary" @click="doLogin(p.key)">扫码/登录</el-button>
            <el-button size="small" @click="doCheck(p.key)">检测登录态</el-button>
          </div>
          <div v-if="p.key === 'youtube'" class="proxy-row">
            <el-input v-model="ytProxy" size="small" placeholder="YouTube 代理，如 http://127.0.0.1:7890">
              <template #append>
                <el-button @click="saveProxy">保存</el-button>
              </template>
            </el-input>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 2. 左侧通用发布配置 + 右侧实时任务日志 -->
    <el-row :gutter="16" class="main-grid">
      <el-col :xs="24" :lg="14">
        <el-card shadow="never" class="form-card">
          <template #header>
            <div class="card-header-flex">
              <span>项目素材与多平台文案（当前项目：{{ currentProjectName || '未命名' }}）</span>
              <el-tag type="info" size="small">已勾选 {{ enabledCount }} 个平台</el-tag>
            </div>
          </template>

          <el-form label-width="96px" size="default">
            <el-form-item label="选择视频">
              <div class="video-picker">
                <el-select
                  v-model="videoPath"
                  filterable
                  allow-create
                  default-first-option
                  placeholder="选择本地视频，或直接粘贴任意视频绝对路径"
                  style="flex: 1"
                >
                  <el-option
                    v-for="v in localVideos"
                    :key="v.path"
                    :label="`[${v.dir}] ${v.name} (${v.size_mb} MB)`"
                    :value="v.path"
                  />
                </el-select>
                <el-upload
                  :show-file-list="false"
                  :action="`${API_BASE}/hub/upload-local`"
                  accept="video/*"
                  :on-success="onVideoUploaded"
                  :on-error="onUploadError"
                >
                  <el-button>上传视频</el-button>
                </el-upload>
              </div>
            </el-form-item>

            <el-form-item label="视频扫描目录">
              <el-input
                v-model="videoDirsText"
                placeholder="可选：该项目存放宣传片的本地目录（多个用英文逗号隔开，如 E:\code\game2\promo）"
              />
            </el-form-item>

            <el-form-item label="可选封面图">
              <div class="video-picker">
                <el-input v-model="thumbnailPath" placeholder="可选：本地封面图片绝对路径（留空则由平台自动截取视频帧）" style="flex: 1" />
                <el-upload
                  :show-file-list="false"
                  :action="`${API_BASE}/hub/upload-local`"
                  accept="image/*"
                  :on-success="onThumbUploaded"
                  :on-error="onUploadError"
                >
                  <el-button>上传封面</el-button>
                </el-upload>
              </div>
            </el-form-item>

            <el-form-item label="推广落地页">
              <div class="utm-row">
                <el-input
                  v-model="targetUrl"
                  placeholder="任意游戏商店页 / 官网 / 预约页链接（留空则不追加）"
                  style="flex: 1"
                />
                <el-switch v-model="appendUtm" active-text="追加 UTM" style="margin-left: 12px" />
                <el-input
                  v-if="appendUtm"
                  v-model="utmCampaign"
                  size="small"
                  style="width: 150px; margin-left: 8px"
                  placeholder="utm_campaign"
                />
              </div>
            </el-form-item>

            <el-form-item label="快捷同步">
              <el-button size="small" @click="syncFromTab(activeTab)">
                将当前标签页的标题 / 简介 / 标签复制到其他中文平台
              </el-button>
            </el-form-item>

            <el-divider content-position="left">按平台微调文案与账号参数</el-divider>

            <el-tabs v-model="activeTab" type="border-card">
              <el-tab-pane v-for="p in platformList" :key="p.key" :name="p.key">
                <template #label>
                  <span>
                    {{ p.short }}
                    <el-badge is-dot :hidden="!forms[p.key].enabled" style="margin-left: 4px" />
                  </span>
                </template>

                <el-form-item label="标题">
                  <el-input v-model="forms[p.key].title" :maxlength="p.key === 'youtube' ? 100 : 80" show-word-limit />
                </el-form-item>
                <el-form-item label="简介">
                  <el-input v-model="forms[p.key].desc" type="textarea" :rows="3" />
                </el-form-item>
                <el-form-item label="标签">
                  <el-input v-model="forms[p.key].tags" placeholder="英文逗号分隔，如：独立游戏,Steam,实机演示" />
                </el-form-item>

                <el-form-item v-if="p.key === 'bilibili'" label="B站分区">
                  <el-select v-model="forms.bilibili.tid" style="width: 240px">
                    <el-option label="单机游戏 (17)" :value="17" />
                    <el-option label="网络游戏 (65)" :value="65" />
                    <el-option label="电子竞技 (171)" :value="171" />
                    <el-option label="手机游戏 (172)" :value="172" />
                    <el-option label="音游 / 其他游戏 (136)" :value="136" />
                  </el-select>
                </el-form-item>

                <el-form-item v-if="p.key === 'youtube'" label="可见性">
                  <el-radio-group v-model="forms.youtube.visibility">
                    <el-radio-button value="public">公开 (Public)</el-radio-button>
                    <el-radio-button value="unlisted">不公开列出 (Unlisted)</el-radio-button>
                    <el-radio-button value="private">私享 (Private)</el-radio-button>
                  </el-radio-group>
                </el-form-item>

                <el-form-item label="定时发布">
                  <el-input v-model="forms[p.key].schedule" placeholder="留空立即发布；定时格式：2027-01-08 20:00" style="width: 280px" />
                </el-form-item>
              </el-tab-pane>
            </el-tabs>

            <div class="submit-bar">
              <el-button
                type="primary"
                size="large"
                :loading="publishing"
                :disabled="enabledCount === 0 || !videoPath"
                @click="doPublish"
              >
                一键发布到已选 {{ enabledCount }} 个平台
              </el-button>
            </div>
          </el-form>
        </el-card>
      </el-col>

      <el-col :xs="24" :lg="10">
        <el-card shadow="never" class="log-card">
          <template #header>
            <div class="card-header-flex">
              <span>实时任务与日志</span>
              <el-select v-model="activeJobId" size="small" placeholder="历史任务" style="width: 210px" @change="fetchJobDetail">
                <el-option
                  v-for="j in jobs"
                  :key="j.id"
                  :label="`[${j.created_at}] ${j.summary}`"
                  :value="j.id"
                />
              </el-select>
            </div>
          </template>

          <div v-if="currentJob" class="job-panel">
            <div class="job-meta">
              <span class="job-title">{{ currentJob.summary }}</span>
              <div style="display: flex; align-items: center; gap: 8px">
                <el-button v-if="currentJob.status === 'running'" size="small" type="danger" plain @click="stopJob">停止</el-button>
                <el-tag :type="statusTag(currentJob.status)" size="small">{{ statusText(currentJob.status) }}</el-tag>
              </div>
            </div>
            <div class="step-tags">
              <el-tag
                v-for="(s, idx) in currentJob.steps"
                :key="idx"
                :type="statusTag(s.status)"
                size="small"
                effect="dark"
                style="margin-right: 6px; margin-bottom: 6px"
              >
                {{ s.platform }} ({{ s.account }}): {{ statusText(s.status) }}
              </el-tag>
            </div>
            <pre ref="logBoxRef" class="log-console">{{ (currentJob.logs || []).join('\n') || '等待输出...' }}</pre>
          </div>
          <el-empty v-else description="点击上方「扫码/登录」「检测登录态」或「一键发布」后，这里会实时显示执行日志" />
        </el-card>
      </el-col>
    </el-row>

    <!-- 新建项目弹窗 -->
    <el-dialog v-model="newProjectVisible" title="新建游戏 / 宣发项目模板" width="460px">
      <el-form label-width="100px">
        <el-form-item label="项目名称">
          <el-input v-model="newProjectForm.name" placeholder="例如：新作B / 工作室开发日志" />
        </el-form-item>
        <el-form-item label="推广落地页">
          <el-input v-model="newProjectForm.target_url" placeholder="可选：Steam 商店页或官网链接" />
        </el-form-item>
        <el-form-item label="默认活动名">
          <el-input v-model="newProjectForm.utm_campaign" placeholder="例如：reveal / demo_launch" />
        </el-form-item>
        <el-form-item label="视频目录">
          <el-input v-model="newProjectForm.video_dir" placeholder="可选：本地宣传片文件夹路径" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="newProjectVisible = false">取消</el-button>
        <el-button type="primary" @click="createProject">创建并切换</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onUnmounted, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import axios from 'axios'
import { ElMessage, ElMessageBox } from 'element-plus'

const API_BASE = '/api'
const route = useRoute()

const platformList = [
  { key: 'bilibili', name: 'B站 (Bilibili)', short: 'B站', badge: 'biliup', tagType: 'primary' },
  { key: 'youtube', name: 'YouTube', short: 'YouTube', badge: '海外', tagType: 'danger' },
  { key: 'douyin', name: '抖音 (Douyin)', short: '抖音', badge: '短视频', tagType: 'info' },
  { key: 'xiaohongshu', name: '小红书 (XHS)', short: '小红书', badge: '种草', tagType: 'warning' },
]

const forms = reactive({
  bilibili: { enabled: true, account: 'main', title: '', desc: '', tags: '', tid: 17, schedule: '' },
  youtube: { enabled: true, account: 'main', title: '', desc: '', tags: '', visibility: 'public', schedule: '' },
  douyin: { enabled: true, account: 'main', title: '', desc: '', tags: '', schedule: '' },
  xiaohongshu: { enabled: true, account: 'main', title: '', desc: '', tags: '', schedule: '' },
})

const projects = ref([])
const selectedProjectId = ref('')
const accountsMap = ref({ bilibili: ['main'], youtube: ['main'], douyin: ['main'], xiaohongshu: ['main'] })
const accountDetails = ref([])
const localVideos = ref([])
const videoPath = ref('')
const videoDirsText = ref('')
const thumbnailPath = ref('')
const targetUrl = ref('')
const appendUtm = ref(true)
const utmCampaign = ref('')
const ytProxy = ref('')
const activeTab = ref('bilibili')
const publishing = ref(false)

const newProjectVisible = ref(false)
const newProjectForm = reactive({ name: '', target_url: '', utm_campaign: 'promo', video_dir: '' })

const jobs = ref([])
const activeJobId = ref('')
const currentJob = ref(null)
const logBoxRef = ref(null)
let pollTimer = null

const enabledCount = computed(() => platformList.filter((p) => forms[p.key].enabled).length)
const currentProjectName = computed(() => projects.value.find((p) => p.id === selectedProjectId.value)?.name || '')
const isAccountLoggedIn = (platform, account) => {
  const hit = accountDetails.value.find((r) => r.platform === platform && r.account === account)
  return Boolean(hit && hit.logged_in)
}

const statusTag = (s) => ({ pending: 'info', running: 'warning', success: 'success', failed: 'danger' }[s] || 'info')
const statusText = (s) => ({ pending: '排队中', running: '执行中', success: '成功', failed: '失败' }[s] || s)

const applyProjectToForm = (proj) => {
  if (!proj) return
  targetUrl.value = proj.target_url || ''
  utmCampaign.value = proj.utm_campaign || ''
  videoDirsText.value = (proj.video_dirs || []).join(', ')
  const defs = proj.defaults || {}
  for (const p of platformList) {
    const d = defs[p.key] || {}
    forms[p.key].enabled = d.enabled !== undefined ? Boolean(d.enabled) : true
    forms[p.key].account = d.account || (accountsMap.value[p.key]?.[0] || 'main')
    forms[p.key].title = d.title || ''
    forms[p.key].desc = d.desc || ''
    forms[p.key].tags = d.tags || ''
    forms[p.key].schedule = ''
    if (p.key === 'bilibili') forms.bilibili.tid = Number(d.tid || 17)
    if (p.key === 'youtube') forms.youtube.visibility = d.visibility || 'public'
  }
}

const loadStatus = async () => {
  try {
    const q = selectedProjectId.value ? `?project_id=${encodeURIComponent(selectedProjectId.value)}` : ''
    const res = await axios.get(`${API_BASE}/hub/status${q}`)
    const data = res.data.data || {}
    accountsMap.value = data.accounts || accountsMap.value
    accountDetails.value = data.account_details || []
    projects.value = data.projects || []
    localVideos.value = data.videos || []
    ytProxy.value = data.yt_proxy || ''

    if (!selectedProjectId.value && projects.value.length > 0) {
      selectedProjectId.value = projects.value[0].id
      applyProjectToForm(projects.value[0])
    }
    if (!videoPath.value && localVideos.value.length > 0) {
      videoPath.value = localVideos.value[0].path
    }
    const jobsRes = await axios.get(`${API_BASE}/hub/jobs`)
    jobs.value = jobsRes.data.data || []
    if (!activeJobId.value && jobs.value.length > 0) {
      activeJobId.value = jobs.value[0].id
      currentJob.value = jobs.value[0]
    }
  } catch (e) {
    ElMessage.error('获取状态失败：' + (e.response?.data?.msg || e.message))
  }
}

const onProjectChange = async (id) => {
  const proj = projects.value.find((p) => p.id === id)
  applyProjectToForm(proj)
  videoPath.value = ''
  await loadStatus()
}

const openNewProjectDialog = () => {
  newProjectForm.name = ''
  newProjectForm.target_url = ''
  newProjectForm.utm_campaign = 'promo'
  newProjectForm.video_dir = ''
  newProjectVisible.value = true
}

const createProject = async () => {
  if (!newProjectForm.name.trim()) {
    ElMessage.warning('请填写项目名称')
    return
  }
  try {
    const res = await axios.post(`${API_BASE}/hub/projects`, {
      name: newProjectForm.name.trim(),
      target_url: newProjectForm.target_url.trim(),
      utm_campaign: newProjectForm.utm_campaign.trim(),
      video_dirs: newProjectForm.video_dir.trim() ? [newProjectForm.video_dir.trim()] : [],
      defaults: {},
    })
    projects.value = res.data.data.projects
    selectedProjectId.value = res.data.data.project.id
    applyProjectToForm(res.data.data.project)
    newProjectVisible.value = false
    ElMessage.success('已创建并切换到新项目模板')
    await loadStatus()
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || e.message)
  }
}

const saveCurrentProject = async () => {
  const proj = projects.value.find((p) => p.id === selectedProjectId.value)
  if (!proj) return
  const defaults = {}
  for (const p of platformList) {
    defaults[p.key] = { ...forms[p.key] }
  }
  const dirs = videoDirsText.value.split(',').map((s) => s.trim()).filter(Boolean)
  try {
    const res = await axios.post(`${API_BASE}/hub/projects`, {
      id: proj.id,
      name: proj.name,
      target_url: targetUrl.value.trim(),
      utm_campaign: utmCampaign.value.trim(),
      video_dirs: dirs,
      defaults,
    })
    projects.value = res.data.data.projects
    ElMessage.success(`已保存「${proj.name}」的账号绑定与默认文案`)
    await loadStatus()
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || e.message)
  }
}

const deleteCurrentProject = async () => {
  const proj = projects.value.find((p) => p.id === selectedProjectId.value)
  if (!proj) return
  try {
    await ElMessageBox.confirm(`确认删除项目模板「${proj.name}」吗？（不会删除任何视频文件或账号 Cookie）`, '删除项目', { type: 'warning' })
    const res = await axios.delete(`${API_BASE}/hub/projects/${proj.id}`)
    projects.value = res.data.data.projects
    selectedProjectId.value = projects.value[0]?.id || ''
    applyProjectToForm(projects.value[0])
    ElMessage.success('项目模板已删除')
  } catch {
    // cancelled
  }
}

const addAccountPrompt = async (platform) => {
  try {
    const { value } = await ElMessageBox.prompt(
      '请输入新账号标识（建议使用英文/拼音，如 studio_main、game2_off）',
      `新增 ${platform} 账号`,
      { inputPattern: /^[A-Za-z0-9_-]{1,32}$/, inputErrorMessage: '仅支持字母、数字、下划线和短横线' }
    )
    const res = await axios.post(`${API_BASE}/hub/account`, { platform, account: value.trim() })
    accountsMap.value = res.data.data
    forms[platform].account = value.trim()
    ElMessage.success(`已新增账号 ${value.trim()}，接下来点「扫码/登录」即可授权`)
  } catch {
    // cancelled
  }
}

const syncFromTab = (sourceKey) => {
  const src = forms[sourceKey]
  for (const key of ['bilibili', 'douyin', 'xiaohongshu']) {
    if (key === sourceKey) continue
    forms[key].title = src.title
    forms[key].desc = src.desc
    forms[key].tags = src.tags
  }
  ElMessage.success('已同步到 B站 / 抖音 / 小红书（YouTube 保持独立，避免中英文混发）')
}

const saveProxy = async () => {
  try {
    await axios.post(`${API_BASE}/hub/config`, { yt_proxy: ytProxy.value })
    ElMessage.success('YouTube 代理配置已写入 conf.py')
  } catch (e) {
    ElMessage.error('保存失败：' + (e.response?.data?.msg || e.message))
  }
}

const onVideoUploaded = (res) => {
  if (res && res.code === 200 && res.data?.path) {
    videoPath.value = res.data.path
    ElMessage.success(`视频已上传：${res.data.name}`)
    loadStatus()
  } else {
    ElMessage.error(res?.msg || '上传失败')
  }
}

const onThumbUploaded = (res) => {
  if (res && res.code === 200 && res.data?.path) {
    thumbnailPath.value = res.data.path
    ElMessage.success(`封面图已上传：${res.data.name}`)
  } else {
    ElMessage.error(res?.msg || '上传失败')
  }
}

const onUploadError = () => ElMessage.error('视频上传失败，请检查后端日志')

const trackJob = (job) => {
  if (!job) return
  activeJobId.value = job.id
  currentJob.value = job
  if (!jobs.value.some((j) => j.id === job.id)) {
    jobs.value.unshift(job)
  }
  startPolling()
}

const doLogin = async (platform) => {
  try {
    const res = await axios.post(`${API_BASE}/hub/login`, {
      platform,
      account: forms[platform].account || 'main',
    })
    ElMessage.success(res.data.msg || '已启动登录')
    trackJob(res.data.data)
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || e.message)
  }
}

const doCheck = async (platform) => {
  try {
    const res = await axios.post(`${API_BASE}/hub/check`, {
      platform,
      account: forms[platform].account || 'main',
    })
    ElMessage.info(res.data.msg || '正在检测')
    trackJob(res.data.data)
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || e.message)
  }
}

const doPublish = async () => {
  const targets = platformList
    .filter((p) => forms[p.key].enabled)
    .map((p) => ({
      platform: p.key,
      account: forms[p.key].account || 'main',
      title: forms[p.key].title,
      desc: forms[p.key].desc || '',
      tags: forms[p.key].tags,
      tid: forms[p.key].tid,
      visibility: forms[p.key].visibility,
      schedule: forms[p.key].schedule,
    }))

  publishing.value = true
  try {
    const res = await axios.post(`${API_BASE}/hub/publish`, {
      file: videoPath.value,
      thumbnail: thumbnailPath.value,
      target_url: targetUrl.value.trim(),
      utm_campaign: utmCampaign.value.trim(),
      append_utm: appendUtm.value,
      targets,
    })
    ElMessage.success(res.data.msg || '已启动多平台发布任务')
    trackJob(res.data.data)
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || e.message)
  } finally {
    publishing.value = false
  }
}

const fetchJobDetail = async () => {
  if (!activeJobId.value) return
  try {
    const res = await axios.get(`${API_BASE}/hub/jobs/${activeJobId.value}`)
    currentJob.value = res.data.data
    const idx = jobs.value.findIndex((j) => j.id === activeJobId.value)
    if (idx >= 0) jobs.value[idx] = currentJob.value
    await nextTick()
    if (logBoxRef.value) {
      logBoxRef.value.scrollTop = logBoxRef.value.scrollHeight
    }
    if (currentJob.value.status !== 'running' && pollTimer) {
      clearInterval(pollTimer)
      pollTimer = null
    }
  } catch {
    // ignore transient poll error
  }
}

const startPolling = () => {
  if (pollTimer) clearInterval(pollTimer)
  pollTimer = setInterval(fetchJobDetail, 1500)
}

const stopJob = async () => {
  if (!activeJobId.value) return
  try {
    const res = await axios.post(`${API_BASE}/hub/jobs/${activeJobId.value}/stop`)
    currentJob.value = res.data.data
    ElMessage.warning('已手动停止任务')
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || e.message)
  }
}

onMounted(async () => {
  await loadStatus()
  if (route.query.video) videoPath.value = String(route.query.video)
  if (route.query.thumbnail) thumbnailPath.value = String(route.query.thumbnail)
})
onUnmounted(() => {
  if (pollTimer) clearInterval(pollTimer)
})
</script>

<style scoped lang="scss">
.multi-publish {
  .page-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
    margin-bottom: 16px;
    h2 {
      margin: 0 0 4px 0;
      font-size: 20px;
    }
    .subtitle {
      margin: 0;
      font-size: 13px;
      color: #606266;
    }
    .project-bar {
      display: flex;
      align-items: center;
      flex-wrap: wrap;
      gap: 8px;
    }
  }

  .platform-cards {
    margin-bottom: 16px;
  }

  .platform-card {
    border: 1px solid #ebeef5;
    transition: all 0.2s;
    &.active {
      border-color: #409eff;
    }
    .card-top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 10px;
      .platform-title {
        font-weight: 600;
        font-size: 14px;
      }
    }
    .account-row {
      display: flex;
      gap: 6px;
      margin-bottom: 10px;
    }
    .card-btns {
      display: flex;
      gap: 8px;
    }
    .proxy-row {
      margin-top: 10px;
    }
  }

  .card-header-flex {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  .video-picker,
  .utm-row {
    display: flex;
    align-items: center;
    gap: 8px;
    width: 100%;
  }

  .submit-bar {
    margin-top: 16px;
    display: flex;
    justify-content: flex-end;
  }

  .job-panel {
    .job-meta {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 8px;
      .job-title {
        font-weight: 600;
        font-size: 14px;
      }
    }
    .step-tags {
      margin-bottom: 10px;
    }
    .log-console {
      background: #111827;
      color: #e5e7eb;
      padding: 12px;
      border-radius: 6px;
      height: 460px;
      overflow-y: auto;
      font-family: Consolas, Monaco, monospace;
      font-size: 12px;
      line-height: 1.5;
      white-space: pre-wrap;
      word-break: break-all;
      margin: 0;
    }
  }
}
</style>
