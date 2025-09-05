// src/router/index.js
import { createRouter, createWebHistory } from "vue-router";
import BookList from "../views/BookList.vue";
import BookDetails from "../views/BookDetails.vue";
import UploadBook from "../views/UploadBook.vue";
import EditBook from "../views/EditBook.vue";

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", name: "home", component: BookList },
    { path: "/upload", name: "upload", component: UploadBook },
    { path: "/books/:id", name: "book-details", component: BookDetails, props: true },
    { path: "/books/:id/edit", name: "book-edit", component: EditBook, props: true },
    { path: "/:pathMatch(.*)*", redirect: "/" }
  ],
  scrollBehavior() { return { top: 0 }; }
});
