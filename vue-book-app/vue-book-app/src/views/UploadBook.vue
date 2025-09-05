<!-- src/views/UploadBook.vue -->
<script setup>
import { ref } from "vue";
import { uploadBook } from "../api";
import { useRouter } from "vue-router";

const router = useRouter();
const file = ref(null);
const uploading = ref(false);
const error = ref("");
const hint = "Select an .epub or .mobi file";

async function onSubmit(e) {
  e.preventDefault();
  error.value = "";
  if (!file.value?.files?.[0]) {
    error.value = "Please choose a file.";
    return;
  }
  try {
    uploading.value = true;
    const data = await uploadBook(file.value.files[0]);
    // Navigate to details screen of the created book
    await router.push(`/books/${data.book_id}`);
  } catch (e) {
    error.value = e?.response?.data?.error || e?.message || "Upload failed.";
  } finally {
    uploading.value = false;
  }
}
</script>

<template>
  <form class="card" @submit="onSubmit">
    <h2 style="margin-top:0;">Upload a Book</h2>
    <div class="field">
      <label>Book file</label>
      <input class="input" ref="file" type="file" accept=".epub,.mobi" />
      <div class="hint">{{ hint }}</div>
    </div>
    <div class="row">
      <button class="btn" :disabled="uploading">{{ uploading ? 'Uploading…' : 'Upload' }}</button>
      <RouterLink class="btn ghost" to="/">Cancel</RouterLink>
      <span class="spacer"></span>
    </div>
    <p v-if="error" class="hint" style="color:var(--danger)">{{ error }}</p>
  </form>
</template>
