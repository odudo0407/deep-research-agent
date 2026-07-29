<script setup>
import { ref } from 'vue'
import SearchBox from './components/SearchBox.vue'
import StatusBar from './components/StatusBar.vue'
import SubQuestionList from './components/SubQuestionList.vue'
import ReportView from './components/ReportView.vue'
import { startResearch, getProgress, getReport, streamProgress } from './api.js'

const status = ref('')
const iteration = ref(0)
const researchId = ref('')
const subQuestions = ref([])
const report = ref(null)
const loading = ref(false)
const error = ref('')

let eventSource = null

async function onSubmit({ query, maxIterations, maxSubQuestions }) {
  error.value = ''
  report.value = null
  subQuestions.value = []
  status.value = 'planning'
  iteration.value = 0
  loading.value = true

  try {
    const data = await startResearch(query, maxIterations, maxSubQuestions)
    researchId.value = data.research_id
    status.value = data.status

    eventSource = streamProgress(
      researchId.value,
      (msg) => {
        status.value = msg.status
        iteration.value = msg.iteration || 0
        if (msg.status === 'completed') {
          eventSource?.close()
          fetchReport()
        } else if (msg.status === 'failed') {
          eventSource?.close()
          error.value = '研究失败，请查看服务日志'
          loading.value = false
        } else {
          fetchProgress()
        }
      },
      () => { eventSource?.close() },
    )
  } catch (e) {
    error.value = e.message
    loading.value = false
  }
}

async function fetchProgress() {
  try {
    const data = await getProgress(researchId.value)
    subQuestions.value = data.sub_questions || []
  } catch (_) {}
}

async function fetchReport() {
  try {
    const data = await getReport(researchId.value)
    report.value = data
  } catch (e) {
    error.value = '获取报告失败: ' + e.message
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <header>
    <h1>Deep Research Agent</h1>
    <span class="badge">v3</span>
  </header>

  <main>
    <SearchBox :loading="loading" @submit="onSubmit" />

    <StatusBar :status="status" :iteration="iteration" />

    <SubQuestionList :items="subQuestions" />

    <div v-if="error" class="error-banner">{{ error }}</div>

    <ReportView v-if="report" :report="report" />

    <div v-if="!report && !error" class="empty-state">
      <p>输入研究问题，点击"开始研究"</p>
      <p class="hint">系统将自动完成：规划 → 搜索 → 浏览 → 提取 → 反思 → 报告</p>
    </div>
  </main>
</template>

<style>
:root {
  --bg: #0f1117;
  --surface: #1a1d27;
  --border: #2a2d3a;
  --text: #e1e4ed;
  --muted: #8b90a0;
  --accent: #6c8aff;
  --accent-dim: #4a5fc0;
  --success: #4ade80;
  --warn: #fbbf24;
  --danger: #f87171;
  --radius: 12px;
}
* { margin: 0; padding: 0; box-sizing: border-box; }
body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  background: var(--bg);
  color: var(--text);
  min-height: 100vh;
}
header {
  padding: 20px 32px;
  border-bottom: 1px solid var(--border);
  display: flex;
  align-items: center;
  gap: 12px;
  background: var(--surface);
}
header h1 { font-size: 1.2rem; font-weight: 600; }
.badge {
  font-size: 0.7rem;
  padding: 3px 8px;
  border-radius: 20px;
  background: var(--accent-dim);
  color: #fff;
}
main {
  max-width: 900px;
  margin: 0 auto;
  padding: 32px 20px;
  display: flex;
  flex-direction: column;
  gap: 24px;
}
.error-banner {
  padding: 12px 16px;
  border-radius: var(--radius);
  background: #3d1a1a;
  border: 1px solid var(--danger);
  color: var(--danger);
  font-size: 0.85rem;
}
.empty-state {
  text-align: center;
  padding: 60px 20px;
  color: var(--muted);
}
.empty-state p { margin: 8px 0; }
.empty-state .hint { font-size: 0.75rem; }
</style>
