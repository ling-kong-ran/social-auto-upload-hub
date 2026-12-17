<template>
  <div class="material-management">
    <div class="page-header">
      <div>
        <h1>素材管理</h1>
        <p class="subtitle">自动汇总本地上传素材与各项目宣传片目录中的视频和封面图，支持在线预览与一键引用</p>
      </div>
      <div class="header-actions">
        <el-upload
          :show-file-list="false"
          :action="`${API_BASE}/hub/upload-local`"
          accept="video/*,image/*"
          :on-success="onUploaded"
          :on-error="() => ElMessage.error('上传失败')"
        >
          <el-button type="primary">上传视频 / 封面</el-button>
        </el-upload>
        <el-button @click="loadMedia" :loading="loading">刷新</el-button>
      </div>
    </div>

    <el-card shadow="never">
      <div class="toolbar">
        <el-tabs v-model="kindFilter">
          <el-tab-pane :label="`全部 (${items.length})`" name="all" />
          <el-tab-pane :label="`视频 (${videoCount})`" name="video" />
          <el-tab-pane :label="`封面图 (${imageCount})`" name="image" />
        </el-tabs>
        <el-input v-model="keyword" placeholder="输入文件名搜索" clearable style="width: 240px" />
      </div>

      <el-table :data="filteredItems" stripe style="width: 100%">
        <el-table-column label="类型" width="90">
          <template #default="{ row }">
            <el-tag :type="row.kind === 'video' ? 'primary' : 'success'" size="small">
              {{ row.kind === 'video' ? '视频' : '封面图' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="name" label="文件名" min-width="220" show-overflow-tooltip />
        <el-table-column prop="dir" label="来源目录" width="120" />
        <el-table-column label="大小" width="100">
          <template #default="{ row }">{{ row.size_mb }} MB</template>
        </el-table-column>
        <el-table-column prop="updated_at" label="更新时间" width="160" />
        <el-table-column label="操作" width="290" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="openPreview(row)">预览</el-button>
            <el-button size="small" type="primary" plain @click="useInPublish(row)">去发布</el-button>
            <el-button size="small" @click="copyPath(row.path)">复制路径</el-button>
            <el-button v-if="row.deletable" size="small" type="danger" plain @click="deleteItem(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="previewVisible" :title="previewItem?.name || '预览'" width="720px" destroy-on-close>
      <div v-if="previewItem" class="preview-body">
        <img
          v-if="previewItem.kind === 'image'"
          :src="`${API_BASE}/hub/file?path=${encodeURIComponent(previewItem.path)}`"
          class="preview-media"
        />
        <video
          v-else
          :src="`${API_BASE}/hub/file?path=${encodeURIComponent(previewItem.path)}`"
          controls
          class="preview-media"
        />
        <div class="preview-path">{{ previewItem.path }}</div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import axios from 'axios'
import { ElMessage, ElMessageBox } from 'element-plus'

const API_BASE = '/api'
const router = useRouter()

const loading = ref(false)
const items = ref([])
const kindFilter = ref('all')
const keyword = ref('')
const previewVisible = ref(false)
const previewItem = ref(null)

const videoCount = computed(() => items.value.filter((i) => i.kind === 'video').length)
const imageCount = computed(() => items.value.filter((i) => i.kind === 'image').length)
const filteredItems = computed(() =>
  items.value.filter((i) => {
    if (kindFilter.value !== 'all' && i.kind !== kindFilter.value) return false
    if (keyword.value && !i.name.toLowerCase().includes(keyword.value.toLowerCase())) return false
    return true
  })
)

const loadMedia = async () => {
  loading.value = true
  try {
    const res = await axios.get(`${API_BASE}/hub/media`)
    items.value = res.data.data || []
  } catch (e) {
    ElMessage.error('加载素材失败：' + (e.response?.data?.msg || e.message))
  } finally {
    loading.value = false
  }
}

const onUploaded = (res) => {
  if (res?.code === 200) {
    ElMessage.success(`已上传：${res.data?.name || ''}`)
    loadMedia()
  } else {
    ElMessage.error(res?.msg || '上传失败')
  }
}

const openPreview = (row) => {
  previewItem.value = row
  previewVisible.value = true
}

const copyPath = async (p) => {
  try {
    await navigator.clipboard.writeText(p)
    ElMessage.success('已复制绝对路径')
  } catch {
    ElMessage.info(p)
  }
}

const useInPublish = (row) => {
  const query = row.kind === 'image' ? { thumbnail: row.path } : { video: row.path }
  router.push({ path: '/multi-publish', query })
}

const deleteItem = async (row) => {
  try {
    await ElMessageBox.confirm(`确认删除上传素材「${row.name}」吗？`, '删除素材', { type: 'warning' })
    await axios.post(`${API_BASE}/hub/media/delete`, { path: row.path })
    ElMessage.success('已删除')
    loadMedia()
  } catch {
    // cancelled
  }
}

onMounted(loadMedia)
</script>

<style scoped lang="scss">
.material-management {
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
  .preview-body {
    text-align: center;
    .preview-media {
      max-width: 100%;
      max-height: 520px;
      border-radius: 6px;
      background: #000;
    }
    .preview-path {
      margin-top: 10px;
      font-size: 12px;
      color: #606266;
      word-break: break-all;
    }
  }
}
</style>
