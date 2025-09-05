<!-- src/views/BookDetails.vue -->
<script setup>
import { onMounted, ref, computed } from "vue";
import { useRoute, RouterLink } from "vue-router";
import { getBookDetails, buildDownloadUrl } from "../api";

const route = useRoute();
const id = computed(() => Number(route.params.id));
const book = ref(null);
const loading = ref(true);
const error = ref("");

const hasEpub = computed(() => !!book.value?.epub_file_path);
const hasMobi = computed(() => !!book.value?.mobi_file_path);

function formatDate(d) {
  if (!d) return "";
  try {
    // backend may return full datetime or date string; show as YYYY-MM-DD
    const dt = new Date(d);
    if (Number.isNaN(dt.getTime())) return String(d);
    return dt.toISOString().slice(0, 10);
  } catch { return String(d); }
}

onMounted(async () => {
  try {
    loading.value = true;
    book.value = await getBookDetails(id.value);
  } catch (e) {
    error.value = e?.response?.data?.error || e?.message || "Failed to load book.";
  } finally {
    loading.value = false;
  }
});
</script>

<template>
  <div v-if="loading" class="card">Loading book…</div>
  <div v-else-if="error" class="card" style="border-color:var(--danger);">{{ error }}</div>
  <div v-else-if="book" class="row">
    <div style="width:280px; max-width:40ch;">
      <img class="cover" :src="book.preview_url" :alt="book.title" @error="($event)=>$event.target.src='/src/assets/placeholder-cover.svg'">
      <div class="row" style="margin-top:12px;">
        <a v-if="hasEpub" class="btn secondary" :href="buildDownloadUrl(book.id,'epub')">Download EPUB</a>
        <a v-if="hasMobi" class="btn secondary" :href="buildDownloadUrl(book.id,'mobi')">Download MOBI</a>
      </div>
    </div>

    <div class="spacer card">
      <div class="row">
        <h2 style="margin:0">{{ book.title || 'Untitled' }}</h2>
        <span class="spacer"></span>
        <RouterLink class="btn" :to="`/books/${book.id}/edit`">Edit</RouterLink>
      </div>
      <p class="muted" style="margin-top:6px;">by {{ book.author || 'Unknown author' }}</p>

      <div class="chipbar" style="margin:10px 0;">
        <span v-if="book.language" class="pill">Lang: {{ book.language }}</span>
        <span v-if="book.isbn" class="pill">ISBN: {{ book.isbn }}</span>
        <span v-if="book.page_count" class="pill">{{ book.page_count }} pages</span>
        <span v-if="book.published_date" class="pill">Published: {{ formatDate(book.published_date) }}</span>
        <span v-if="book.is_part_of_series" class="pill">Series: {{ book.series_name || 'Yes' }} <template v-if="book.series_position">#{{ book.series_position }}</template></span>
      </div>

      <div v-if="book.categories && book.categories.length" style="margin:10px 0;">
        <strong>Categories:</strong>
        <span class="muted">
          <template v-for="(c,i) in book.categories">
            {{ c }}<span v-if="i < book.categories.length-1">, </span>
          </template>
        </span>
      </div>

      <div class="field">
        <label>Description</label>
        <div class="card" style="white-space:pre-wrap;">{{ book.description || '—' }}</div>
      </div>
    </div>
  </div>
</template>

<script>
export default { methods: { buildDownloadUrl } };
</script>
