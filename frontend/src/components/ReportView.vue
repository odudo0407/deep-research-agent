<script setup>
import { computed } from 'vue'
import { marked } from 'marked'

const props = defineProps({ report: Object })

const html = computed(() => {
  if (!props.report?.sections) return ''
  const md = props.report.sections
    .map(s => `## ${s.heading}\n\n${s.content}`)
    .join('\n\n')
  return marked.parse(md)
})
</script>

<template>
  <div v-if="report" class="report-card">
    <h1>{{ report.title }}</h1>
    <div class="report-body" v-html="html"></div>

    <div v-if="report.stats" class="stats-row">
      <span>事实: {{ report.stats.total_facts || 0 }}</span>
      <span>来源: {{ report.stats.total_sources || 0 }}</span>
      <span>迭代: {{ report.stats.iterations || 0 }}</span>
      <span>耗时: {{ (report.stats.duration_seconds || 0).toFixed(1) }}s</span>
    </div>

    <div v-if="report.citations?.length" class="citations">
      <h3>参考来源</h3>
      <ol>
        <li v-for="c in report.citations" :key="c.index">
          <a :href="c.url" target="_blank">{{ c.title || c.url }}</a>
        </li>
      </ol>
    </div>
  </div>
</template>

<style scoped>
.report-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 28px 32px;
  line-height: 1.7;
}
.report-card h1 { font-size: 1.5rem; margin-bottom: 20px; }
.report-body :deep(h2) { font-size: 1.15rem; margin: 24px 0 10px; color: var(--accent); }
.report-body :deep(h3) { font-size: 1rem; margin: 16px 0 8px; }
.report-body :deep(p) { margin: 8px 0; color: #cdd1db; }
.report-body :deep(ul), .report-body :deep(ol) { padding-left: 20px; margin: 8px 0; }
.report-body :deep(li) { margin: 4px 0; }
.report-body :deep(a) { color: var(--accent); }
.report-body :deep(blockquote) {
  border-left: 3px solid var(--accent);
  padding-left: 14px;
  margin: 12px 0;
  color: var(--muted);
}
.report-body :deep(code) { background: #252830; padding: 2px 6px; border-radius: 4px; font-size: 0.85em; }
.report-body :deep(pre) { background: #252830; padding: 14px; border-radius: 8px; overflow-x: auto; margin: 10px 0; }
.report-body :deep(pre code) { padding: 0; background: none; }
.stats-row {
  display: flex;
  gap: 20px;
  margin-top: 16px;
  font-size: 0.78rem;
  color: var(--muted);
}
.citations {
  margin-top: 20px;
  padding-top: 16px;
  border-top: 1px solid var(--border);
}
.citations h3 { font-size: 0.9rem; color: var(--muted); margin-bottom: 8px; }
.citations ol { font-size: 0.8rem; color: var(--muted); padding-left: 20px; }
.citations a { color: var(--accent); }
</style>
