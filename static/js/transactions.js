/**
 * Transactions page logic: full CRUD, search, multi-filter, and sorting.
 */

(() => {
  let categories = [];
  let searchTimer = null;

  async function loadCategories() {
    try {
      const res = await App.apiRequest("/api/categories");
      categories = res.data || [];
      populateFilterCategories();
      populateModalCategories("expense");
    } catch (err) {
      App.showToast("Failed to load categories.", "error");
    }
  }

  function populateFilterCategories() {
    const filterCat = document.getElementById("filterCategory");
    const selectedType = document.getElementById("filterType").value;
    const currentValue = filterCat.value;

    const uniqueNames = [
      ...new Set(
        categories
          .filter((c) => !selectedType || c.type === selectedType)
          .map((c) => c.name)
      ),
    ];

    filterCat.innerHTML =
      '<option value="">All Categories</option>' +
      uniqueNames
        .map((name) => `<option value="${App.escapeHtml(name)}">${App.escapeHtml(name)}</option>`)
        .join("");

    if (uniqueNames.includes(currentValue)) {
      filterCat.value = currentValue;
    }
  }

  function populateModalCategories(type, selectedName = "") {
    const select = document.getElementById("txCategory");
    const filtered = categories.filter((c) => c.type === type);
    select.innerHTML = filtered
      .map((c) => `<option value="${App.escapeHtml(c.name)}">${App.escapeHtml(c.name)}</option>`)
      .join("");

    if (selectedName && filtered.some((c) => c.name === selectedName)) {
      select.value = selectedName;
    } else if (selectedName) {
      // Preserve historical custom category name even if deleted from categories table
      const opt = document.createElement("option");
      opt.value = selectedName;
      opt.textContent = selectedName;
      select.appendChild(opt);
      select.value = selectedName;
    }
  }

  async function loadTransactions() {
    const loading = document.getElementById("txLoading");
    const empty = document.getElementById("txEmpty");
    const wrapper = document.getElementById("txTableWrapper");
    const tbody = document.getElementById("transactionsBody");
    const countBadge = document.getElementById("txCountBadge");

    const params = new URLSearchParams();
    const search = document.getElementById("searchInput").value.trim();
    const type = document.getElementById("filterType").value;
    const category = document.getElementById("filterCategory").value;
    const startDate = document.getElementById("filterStartDate").value;
    const endDate = document.getElementById("filterEndDate").value;
    const [sortBy, sortOrder] = document.getElementById("sortSelect").value.split(":");

    if (search) params.set("search", search);
    if (type) params.set("type", type);
    if (category) params.set("category", category);
    if (startDate) params.set("start_date", startDate);
    if (endDate) params.set("end_date", endDate);
    params.set("sort_by", sortBy);
    params.set("sort_order", sortOrder);

    try {
      const res = await App.apiRequest(`/api/transactions?${params.toString()}`);
      const rows = res.data || [];
      loading.hidden = true;
      countBadge.textContent = `${rows.length} ${rows.length === 1 ? "record" : "records"}`;

      if (rows.length === 0) {
        empty.hidden = false;
        wrapper.hidden = true;
        tbody.innerHTML = "";
        return;
      }

      empty.hidden = true;
      wrapper.hidden = false;

      tbody.innerHTML = rows
        .map((tx) => {
          const isIncome = tx.type === "income";
          const badgeClass = isIncome ? "badge-income" : "badge-expense";
          const amountClass = isIncome ? "amount-income" : "amount-expense";
          const sign = isIncome ? "+" : "-";
          return `
            <tr>
              <td>${App.escapeHtml(App.formatDate(tx.date))}</td>
              <td><span class="badge ${badgeClass}">${isIncome ? "Income" : "Expense"}</span></td>
              <td><strong>${App.escapeHtml(tx.category)}</strong></td>
              <td>${App.escapeHtml(tx.description || "—")}</td>
              <td class="text-right ${amountClass}">${sign}${App.formatCurrency(tx.amount)}</td>
              <td class="text-right">
                <div class="action-group">
                  <button type="button" class="btn btn-secondary btn-sm edit-tx-btn" data-id="${tx.id}" title="Edit">
                    <i class="fa-solid fa-pen"></i>
                  </button>
                  <button type="button" class="btn btn-danger btn-sm delete-tx-btn" data-id="${tx.id}" title="Delete">
                    <i class="fa-solid fa-trash"></i>
                  </button>
                </div>
              </td>
            </tr>
          `;
        })
        .join("");
    } catch (err) {
      loading.hidden = true;
      App.showToast(err.message || "Failed to load transactions.", "error");
    }
  }

  function openTxModal(tx = null) {
    const modal = document.getElementById("txModal");
    const title = document.getElementById("txModalTitle");
    const form = document.getElementById("txForm");
    const errorBox = document.getElementById("txFormError");

    form.reset();
    errorBox.hidden = true;

    if (tx) {
      title.innerHTML = '<i class="fa-solid fa-pen-to-square"></i> Edit Transaction';
      document.getElementById("txId").value = tx.id;
      form.querySelector(`input[name="txType"][value="${tx.type}"]`).checked = true;
      document.getElementById("txAmount").value = Number(tx.amount).toFixed(2);
      document.getElementById("txDate").value = tx.date;
      document.getElementById("txDescription").value = tx.description || "";
      populateModalCategories(tx.type, tx.category);
    } else {
      title.innerHTML = '<i class="fa-solid fa-plus-circle text-success"></i> Add Transaction';
      document.getElementById("txId").value = "";
      form.querySelector('input[name="txType"][value="expense"]').checked = true;
      document.getElementById("txDate").value = App.todayISO();
      populateModalCategories("expense");
    }

    modal.hidden = false;
  }

  async function handleEditClick(id) {
    try {
      const res = await App.apiRequest(`/api/transactions/${id}`);
      openTxModal(res.data);
    } catch (err) {
      App.showToast(err.message || "Could not load transaction.", "error");
    }
  }

  async function handleDeleteClick(id) {
    const confirmed = await App.showConfirm({
      title: "Delete Transaction",
      message: "Are you sure you want to delete this transaction? This action cannot be undone.",
      okText: "Delete",
    });
    if (!confirmed) return;

    try {
      await App.apiRequest(`/api/transactions/${id}`, { method: "DELETE" });
      App.showToast("Transaction deleted.");
      await loadTransactions();
    } catch (err) {
      App.showToast(err.message || "Failed to delete transaction.", "error");
    }
  }

  function bindEvents() {
    const modal = document.getElementById("txModal");
    const form = document.getElementById("txForm");
    const errorBox = document.getElementById("txFormError");

    document.getElementById("addTransactionBtn").addEventListener("click", () => openTxModal(null));
    document.getElementById("closeTxModal").addEventListener("click", () => (modal.hidden = true));
    document.getElementById("cancelTxBtn").addEventListener("click", () => (modal.hidden = true));
    modal.addEventListener("click", (e) => {
      if (e.target === modal) modal.hidden = true;
    });

    form.querySelectorAll('input[name="txType"]').forEach((radio) => {
      radio.addEventListener("change", (e) => {
        populateModalCategories(e.target.value);
      });
    });

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      errorBox.hidden = true;

      const id = document.getElementById("txId").value;
      const type = form.querySelector('input[name="txType"]:checked').value;
      const amount = parseFloat(document.getElementById("txAmount").value);
      const date = document.getElementById("txDate").value;
      const category = document.getElementById("txCategory").value;
      const description = document.getElementById("txDescription").value.trim();

      if (!Number.isFinite(amount) || amount <= 0) {
        errorBox.textContent = "Amount must be greater than 0.";
        errorBox.hidden = false;
        return;
      }
      if (!date) {
        errorBox.textContent = "Please enter a valid transaction date.";
        errorBox.hidden = false;
        return;
      }

      const saveBtn = document.getElementById("saveTxBtn");
      saveBtn.disabled = true;

      try {
        const url = id ? `/api/transactions/${id}` : "/api/transactions";
        const method = id ? "PUT" : "POST";
        await App.apiRequest(url, {
          method,
          body: JSON.stringify({ type, amount, category, description, date }),
        });
        modal.hidden = true;
        App.showToast(id ? "Transaction updated." : "Transaction added.");
        await loadTransactions();
      } catch (err) {
        errorBox.textContent = err.message;
        errorBox.hidden = false;
      } finally {
        saveBtn.disabled = false;
      }
    });

    // Event delegation for edit/delete row buttons
    document.getElementById("transactionsBody").addEventListener("click", (e) => {
      const editBtn = e.target.closest(".edit-tx-btn");
      if (editBtn) {
        handleEditClick(editBtn.dataset.id);
        return;
      }
      const delBtn = e.target.closest(".delete-tx-btn");
      if (delBtn) {
        handleDeleteClick(delBtn.dataset.id);
      }
    });

    // Filters & search
    document.getElementById("searchInput").addEventListener("input", () => {
      clearTimeout(searchTimer);
      searchTimer = setTimeout(loadTransactions, 250);
    });

    document.getElementById("filterType").addEventListener("change", () => {
      populateFilterCategories();
      loadTransactions();
    });

    ["filterCategory", "filterStartDate", "filterEndDate", "sortSelect"].forEach((id) => {
      document.getElementById(id).addEventListener("change", loadTransactions);
    });

    // Sortable table column headers
    document.querySelectorAll("th.sortable").forEach((th) => {
      th.addEventListener("click", () => {
        const col = th.dataset.sort;
        const sortSelect = document.getElementById("sortSelect");
        const [curCol, curDir] = sortSelect.value.split(":");
        const nextDir = curCol === col && curDir === "desc" ? "asc" : "desc";
        sortSelect.value = `${col}:${nextDir}`;
        loadTransactions();
      });
    });

    document.getElementById("resetFiltersBtn").addEventListener("click", () => {
      document.getElementById("searchInput").value = "";
      document.getElementById("filterType").value = "";
      document.getElementById("filterStartDate").value = "";
      document.getElementById("filterEndDate").value = "";
      document.getElementById("sortSelect").value = "date:desc";
      populateFilterCategories();
      document.getElementById("filterCategory").value = "";
      loadTransactions();
    });
  }

  document.addEventListener("DOMContentLoaded", async () => {
    bindEvents();
    await loadCategories();
    await loadTransactions();
  });
})();
