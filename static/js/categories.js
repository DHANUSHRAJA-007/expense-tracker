/**
 * Categories page logic: view default/custom categories, add custom categories, delete custom ones.
 */

(() => {
  async function loadCategories() {
    try {
      const res = await App.apiRequest("/api/categories");
      const all = res.data || [];

      const incomeCats = all.filter((c) => c.type === "income");
      const expenseCats = all.filter((c) => c.type === "expense");

      renderCategoryList("incomeCatList", "incomeCatLoading", "incomeCatCount", incomeCats);
      renderCategoryList("expenseCatList", "expenseCatLoading", "expenseCatCount", expenseCats);
    } catch (err) {
      App.showToast(err.message || "Failed to load categories.", "error");
    }
  }

  function renderCategoryList(listId, loadingId, countId, items) {
    const listEl = document.getElementById(listId);
    const loadingEl = document.getElementById(loadingId);
    const countEl = document.getElementById(countId);

    loadingEl.hidden = true;
    listEl.hidden = false;
    countEl.textContent = String(items.length);

    if (items.length === 0) {
      listEl.innerHTML = '<li class="state-box"><p>No categories found.</p></li>';
      return;
    }

    listEl.innerHTML = items
      .map((cat) => {
        const isDefault = Number(cat.is_default) === 1;
        const txCount = Number(cat.transaction_count) || 0;
        const countLabel = `${txCount} ${txCount === 1 ? "transaction" : "transactions"}`;
        const rightControl = isDefault
          ? '<span class="badge badge-neutral">Default</span>'
          : `<button type="button" class="btn btn-danger btn-sm delete-cat-btn" data-id="${cat.id}" data-name="${App.escapeHtml(cat.name)}">
               <i class="fa-solid fa-trash"></i> Delete
             </button>`;

        return `
          <li class="category-item">
            <div class="category-meta">
              <span class="category-name">${App.escapeHtml(cat.name)}</span>
              <span class="category-count">${countLabel}</span>
            </div>
            ${rightControl}
          </li>
        `;
      })
      .join("");
  }

  function bindEvents() {
    const form = document.getElementById("categoryForm");
    const errorBox = document.getElementById("catFormError");

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      errorBox.hidden = true;

      const name = document.getElementById("catName").value.trim();
      const type = document.getElementById("catType").value;

      if (!name) {
        errorBox.textContent = "Please enter a category name.";
        errorBox.hidden = false;
        return;
      }

      const addBtn = document.getElementById("addCategoryBtn");
      addBtn.disabled = true;

      try {
        await App.apiRequest("/api/categories", {
          method: "POST",
          body: JSON.stringify({ name, type }),
        });
        form.reset();
        App.showToast(`Category "${name}" added.`);
        await loadCategories();
      } catch (err) {
        errorBox.textContent = err.message;
        errorBox.hidden = false;
      } finally {
        addBtn.disabled = false;
      }
    });

    document.addEventListener("click", async (e) => {
      const btn = e.target.closest(".delete-cat-btn");
      if (!btn) return;

      const id = btn.dataset.id;
      const name = btn.dataset.name;
      const confirmed = await App.showConfirm({
        title: "Delete Custom Category",
        message: `Delete "${name}"? Existing transactions will keep their category label.`,
        okText: "Delete",
      });
      if (!confirmed) return;

      try {
        await App.apiRequest(`/api/categories/${id}`, { method: "DELETE" });
        App.showToast(`Category "${name}" deleted.`);
        await loadCategories();
      } catch (err) {
        App.showToast(err.message || "Failed to delete category.", "error");
      }
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    bindEvents();
    loadCategories();
  });
})();
