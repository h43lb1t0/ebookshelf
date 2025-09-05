<!-- src/App.vue -->
<template>
  <div>
    <header class="container" style="padding-bottom:0;">
      <div class="row">
        <RouterLink to="/" style="text-decoration:none;">
          <h1 style="margin:0; letter-spacing:.3px;">📚 My Library</h1>
        </RouterLink>
        <span class="spacer"></span>
        <RouterLink class="btn ghost" to="/upload">+ Upload</RouterLink>
      </div>
      <p class="muted" style="margin:6px 0 24px 0;">
        Manage your EPUB/MOBI collection. Use <span class="kbd">G</span> on edit to fetch Google Books data.
      </p>
    </header>
    <main class="container">
      <RouterView />
    </main>
  </div>
</template>
