<!-- src/views/BookList.vue -->
<script setup>
import { onMounted, ref, computed } from "vue";
import { getAllBooks } from "../api";

const books = ref([]);
const q = ref("");

const filtered = computed(() => {
  const s = q.value.trim().toLowerCase();
  if (!s) return books.value;
  return books.value.filter(b =>
    (b.title || "").toLowerCase().includes(s) ||
    (b.author || "").toLowerCase().includes(s)
  );
});

const loading = ref(true);
const error = ref("");

onMounted(async () => {
  try {
    loading.value = true;
    books.value = await getAllBooks();
  } catch (e) {
    error.value = e?.response?.data?.error || e?.message || "Failed to load books.";
  } finally {
    loading.value = false;
  }
});
</script>

<template>
  <div>
    <div class="toolbar">
      <input class="input" v-model="q" placeholder="Search by title or author…" style="min-width:260px;" />
      <RouterLink class="btn secondary" to="/upload">Upload Book</RouterLink>
      <span class="spacer"></span>
      <span class="muted">{{ filtered.length }} result(s)</span>
    </div>

    <div v-if="loading" class="card">Loading your library…</div>
    <div v-else-if="error" class="card" style="border-color:var(--danger);">{{ error }}</div>
    <div v-else>
      <div v-if="!filtered.length" class="emptystate">
        <p>No books yet. Try uploading an EPUB/MOBI.</p>
        <RouterLink class="btn" to="/upload">Upload a Book</RouterLink>
      </div>
      <div v-else class="grid">
        <article v-for="b in filtered" :key="b.id" class="card">
          <RouterLink :to="`/books/${b.id}`" style="text-decoration:none; color:inherit;">
            <img class="cover" :src="b.preview_url" :alt="b.title" @error="($event)=>$event.target.src='/src/assets/placeholder-cover.svg'">
            <h3 style="margin:10px 0 4px 0; font-size:18px;">{{ b.title || 'Untitled' }}</h3>
            <div class="muted">{{ b.author || 'Unknown author' }}</div>
          </RouterLink>
        </article>
      </div>
    </div>
  </div>
</template>
