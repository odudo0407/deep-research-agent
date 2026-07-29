<script setup>
import { ref } from 'vue'

const props = defineProps({ loading: Boolean })
const emit = defineEmits(['submit'])

const query = ref('')
const maxIterations = ref(3)
const maxSubQuestions = ref(5)

function handleSubmit() {
  if (!query.value.trim() || props.loading) return
  emit('submit', {
    query: query.value.trim(),
    maxIterations: maxIterations.value,
    maxSubQuestions: maxSubQuestions.value,
  })
}
</script>

<template>
  <div class="search-row">
    <input
      v-model="query"
      placeholder="输入研究问题，例如：2026年AI Agent框架发展趋势"
      :disabled="loading"
      @keydown.enter="handleSubmit"
    />
    <button :disabled="loading || !query.trim()" @click="handleSubmit">
      {{ loading ? '研究中...' : '开始研究' }}
    </button>
  </div>

  <div class="config-row">
    <label>
      最大迭代
      <input type="number" v-model.number="maxIterations" min="1" max="10" :disabled="loading" />
    </label>
    <label>
      最大子问题
      <input type="number" v-model.number="maxSubQuestions" min="1" max="10" :disabled="loading" />
    </label>
  </div>
</template>

<style scoped>
.search-row {
  display: flex;
  gap: 10px;
}
.search-row input {
  flex: 1;
  padding: 14px 18px;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  background: var(--surface);
  color: var(--text);
  font-size: 0.95rem;
  outline: none;
  transition: border-color .2s;
}
.search-row input:focus { border-color: var(--accent); }
.search-row input::placeholder { color: var(--muted); }
.search-row button {
  padding: 14px 28px;
  border: none;
  border-radius: var(--radius);
  background: var(--accent);
  color: #fff;
  font-size: 0.95rem;
  font-weight: 600;
  cursor: pointer;
  transition: background .2s;
  white-space: nowrap;
}
.search-row button:hover:not(:disabled) { background: #7b95ff; }
.search-row button:disabled { background: var(--border); color: var(--muted); cursor: not-allowed; }
.config-row {
  display: flex;
  gap: 16px;
  font-size: 0.8rem;
  color: var(--muted);
}
.config-row label { display: flex; align-items: center; gap: 6px; }
.config-row input[type="number"] {
  width: 52px;
  padding: 4px 8px;
  border: 1px solid var(--border);
  border-radius: 6px;
  background: var(--surface);
  color: var(--text);
  text-align: center;
  outline: none;
}
</style>
