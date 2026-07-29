<script setup>
defineProps({ items: Array })
</script>

<template>
  <div v-if="items.length" class="sq-list">
    <span
      v-for="(sq, i) in items"
      :key="i"
      class="chip"
      :class="{ done: sq.completed }"
    >
      {{ sq.completed ? '✓ ' : '' }}{{ sq.question }}
      <template v-if="sq.facts_count"> ({{ sq.facts_count }} facts)</template>
    </span>
  </div>
</template>

<style scoped>
.sq-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.chip {
  padding: 6px 12px;
  border-radius: 20px;
  font-size: 0.78rem;
  background: var(--surface);
  border: 1px solid var(--border);
}
.chip.done { border-color: var(--success); color: var(--success); }
</style>
