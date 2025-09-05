<!-- src/views/EditBook.vue -->
<script setup>
import { onMounted, ref, computed, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { getBookDetails, updateBook, getGoogleSuggestions } from "../api";

const route = useRoute();
const router = useRouter();
const id = computed(() => Number(route.params.id));

const loading = ref(true);
const saving = ref(false);
const fetchingGb = ref(false);
const error = ref("");
const gbError = ref("");

const model = ref({
  title: "",
  author: "",
  published_date: "",
  description: "",
  isbn: "",
  page_count: "",
  categories: [],
  language: "",
  is_part_of_series: false,
  series_name: "",
  series_position: ""
});

const categoriesText = ref(""); // UI field (comma or JSON)
watch(() => model.value.categories, (nv) => {
  if (Array.isArray(nv)) categoriesText.value = nv.join(", ");
  else if (typeof nv === "string") categoriesText.value = nv;
  else categoriesText.value = "";
}, { immediate: true });

function applyCategoriesFromText() {
  const raw = (categoriesText.value || "").trim();
  if (!raw) { model.value.categories = []; return; }
  try {
    // allow JSON array or comma list
    if (raw.startsWith("[")) {
      const arr = JSON.parse(raw);
      model.value.categories = Array.isArray(arr) ? arr : [];
    } else {
      model.value.categories = raw.split(",").map(s => s.trim()).filter(Boolean);
    }
  } catch {
    // fallback: comma split
    model.value.categories = raw.split(",").map(s => s.trim()).filter(Boolean);
  }
}

const suggestions = ref([]); // Google Books suggestions

onMounted(async () => {
  try {
    loading.value = true;
    const data = await getBookDetails(id.value);
    // seed model
    Object.assign(model.value, {
      title: data.title ?? "",
      author: data.author ?? "",
      published_date: data.published_date ?? "",
      description: data.description ?? "",
      isbn: data.isbn ?? "",
      page_count: data.page_count ?? "",
      categories: Array.isArray(data.categories) ? data.categories : (data.categories ?? []),
      language: data.language ?? "",
      is_part_of_series: !!data.is_part_of_series,
      series_name: data.series_name ?? "",
      series_position: data.series_position ?? ""
    });
    categoriesText.value = Array.isArray(model.value.categories) ? model.value.categories.join(", ") : (model.value.categories || "");
  } catch (e) {
    error.value = e?.response?.data?.error || e?.message || "Failed to load book.";
  } finally {
    loading.value = false;
  }

  // Keyboard shortcut: G to fetch Google suggestions
  window.addEventListener("keydown", onKey);
});

function onKey(e) {
  if ((e.key === "g" || e.key === "G") && !e.metaKey && !e.ctrlKey && !e.altKey) {
    e.preventDefault();
    fetchSuggestions();
  }
}

async function fetchSuggestions() {
  gbError.value = "";
  suggestions.value = [];
  try {
    fetchingGb.value = true;
    suggestions.value = await getGoogleSuggestions(id.value);
    if (!Array.isArray(suggestions.value)) suggestions.value = [];
  } catch (e) {
    gbError.value = e?.response?.data?.error || e?.message || "Failed to fetch Google Books data.";
  } finally {
    fetchingGb.value = false;
  }
}

function applySuggestion(s) {
  // s is an item from your GoogleBooksAPI().search_books return (GoogleBook-like)
  // We'll map common fields if present (defensive checks).
  model.value.title = s.title ?? model.value.title;
  model.value.author = s.authors?.join(", ") || s.author || model.value.author;
  model.value.published_date = s.publishedDate || s.published_date || model.value.published_date;
  model.value.description = s.description ?? model.value.description;
  model.value.isbn = (s.isbn10 || s.isbn13 || s.industryIdentifiers?.[0]?.identifier) || model.value.isbn;
  model.value.page_count = s.pageCount || s.page_count || model.value.page_count;
  const cats = s.categories || s.category || [];
  if (cats && Array.isArray(cats)) model.value.categories = cats;
  else if (typeof cats === "string") model.value.categories = cats.split(",").map(x=>x.trim()).filter(Boolean);
  model.value.language = s.language || model.value.language;
  categoriesText.value = Array.isArray(model.value.categories) ? model.value.categories.join(", ") : (model.value.categories || "");
}

async function onSave() {
  error.value = "";
  try {
    applyCategoriesFromText();
    saving.value = true;

    // Backend accepts "categories" as array or a JSON string. We'll send array directly.
    const payload = {
      ...model.value,
      // Ensure numeric fields are numbers when possible
      page_count: model.value.page_count ? Number(model.value.page_count) : null,
      series_position: model.value.series_position ? Number(model.value.series_position) : null
    };

    const updated = await updateBook(id.value, payload);
    await router.push(`/books/${updated.id}`);
  } catch (e) {
    error.value = e?.response?.data?.error || e?.message || "Failed to save.";
  } finally {
    saving.value = false;
  }
}
</script>

<template>
  <div v-if="loading" class="card">Loading…</div>
  <div v-else class="row">
    <form class="card" style="flex:2; min-width: 300px;" @submit.prevent="onSave">
      <h2 style="margin-top:0;">Edit Book</h2>

      <div class="grid" style="grid-template-columns: 1fr 1fr;">
        <div class="field">
          <label>Title</label>
          <input class="input" v-model="model.title" placeholder="Title" />
        </div>
        <div class="field">
          <label>Author</label>
          <input class="input" v-model="model.author" placeholder="Author(s)" />
        </div>
        <div class="field">
          <label>Published Date</label>
          <input class="input" v-model="model.published_date" placeholder="YYYY-MM-DD or YYYY" />
        </div>
        <div class="field">
          <label>Language</label>
          <input class="input" v-model="model.language" placeholder="e.g. en, de" />
        </div>
        <div class="field">
          <label>ISBN</label>
          <input class="input" v-model="model.isbn" placeholder="ISBN" />
        </div>
        <div class="field">
          <label>Page Count</label>
          <input class="input" type="number" min="0" v-model="model.page_count" placeholder="e.g. 320" />
        </div>
      </div>

      <div class="field">
        <label>Categories <span class="muted">(comma list or JSON array)</span></label>
        <input class="input" v-model="categoriesText" placeholder='e.g. "Fiction, Thriller" or ["Fiction","Thriller"]' />
      </div>

      <div class="field">
        <label>Description</label>
        <textarea class="textarea" v-model="model.description" placeholder="Synopsis…"></textarea>
      </div>

      <div class="grid" style="grid-template-columns: 1fr 1fr 1fr;">
        <div class="field">
          <label>Part of a Series?</label>
          <select class="input" v-model="model.is_part_of_series">
            <option :value="false">No</option>
            <option :value="true">Yes</option>
          </select>
        </div>
        <div class="field">
          <label>Series Name</label>
          <input class="input" v-model="model.series_name" placeholder="Series name" />
        </div>
        <div class="field">
          <label>Series Position</label>
          <input class="input" type="number" min="0" v-model="model.series_position" placeholder="e.g. 1" />
        </div>
      </div>

      <div class="row" style="margin-top: 10px;">
        <button class="btn" :disabled="saving">{{ saving ? 'Saving…' : 'Save Changes' }}</button>
        <RouterLink class="btn ghost" :to="`/books/${id}`">Cancel</RouterLink>
        <span class="spacer"></span>
        <button type="button" class="btn secondary" :disabled="fetchingGb" @click="fetchSuggestions">
          {{ fetchingGb ? 'Fetching…' : 'Fetch from Google Books' }} <span class="hint" style="margin-left:6px;">(G)</span>
        </button>
      </div>

      <p v-if="error" class="hint" style="color:var(--danger); margin-top:10px;">{{ error }}</p>
      <p v-if="gbError" class="hint" style="color:var(--danger); margin-top:10px;">{{ gbError }}</p>
    </form>

    <aside class="card" style="flex:1; min-width:280px;">
      <h3 style="margin-top:0;">Google Books Suggestions</h3>
      <p class="muted" v-if="!suggestions.length">Click “Fetch from Google Books” to load suggestions.</p>
      <div v-else class="grid" style="grid-template-columns: 1fr;">
        <div v-for="(s, i) in suggestions" :key="i" class="card">
          <div style="font-weight:600;">{{ s.title || 'Unknown title' }}</div>
          <div class="muted" style="margin:2px 0 8px 0;">{{ (s.authors && s.authors.join(', ')) || s.author || 'Unknown author' }}</div>
          <div class="hint">Published: {{ s.publishedDate || s.published_date || '—' }}</div>
          <div class="hint">ISBN: {{ s.isbn13 || s.isbn10 || (s.industryIdentifiers && s.industryIdentifiers[0]?.identifier) || '—' }}</div>
          <div class="hint">Pages: {{ s.pageCount || s.page_count || '—' }}</div>
          <div class="hint" style="margin-top:6px; max-height: 7em; overflow:auto;">
            {{ s.description || '—' }}
          </div>
          <div class="row" style="margin-top:10px;">
            <button class="btn secondary" @click="applySuggestion(s)">Apply</button>
          </div>
        </div>
      </div>
    </aside>
  </div>
</template>

<script>
export default {
  unmounted() {
    window.removeEventListener("keydown", this.onKey);
  }
}
</script>
