<script setup>
import { computed } from 'vue'

const props = defineProps({
  status: String,
  iteration: Number,
})

const label = computed(() => {
  const map = {
    pending: '等待中',
    planning: '规划子问题...',
    researching: `搜索 & 提取中 (第 ${props.iteration} 轮)`,
    generating_report: '生成报告中...',
    completed: '完成',
    failed: '失败',
  }
  return map[props.status] || props.status || ''
})

const dotClass = computed(() => ({
  running: ['pending', 'planning', 'researching', 'generating_report'].includes(props.status),
  done: props.status === 'completed',
  failed: props.status === 'failed',
}))
</script>

<template>
  <div v-if="status" class="status-bar">
    <span class="dot" :class="dotClass"></span>
    <span>{{ label }}</span>
  </div>
</template>

<style scoped>
.status-bar {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  border-radius: var(--radius);
  background: var(--surface);
  border: 1px solid var(--border);
  font-size: 0.85rem;
}
.dot {
  width: 8px; height: 8px;
  border-radius: 50%;
  background: var(--muted);
}
.dot.running { background: var(--warn); animation: pulse 1.2s infinite; }
.dot.done { background: var(--success); }
.dot.failed { background: var(--danger); }
@keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.4; } }
</style>
