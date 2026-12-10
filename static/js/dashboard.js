/**
 * Dashboard page logic: KPI cards, Chart.js visualizations, recent transactions, and quick-add modal.
 */

(() => {
  let monthlyChart = null;
  let categoryChart = null;
  let allCategories = [];

  const CHART_COLORS = [
    "#112d4e",
    "#059669",
    "#3b82f6",
    "#f59e0b",
    "#8b5cf6",
    "#ec4899",
    "#14b8a6",
    "#ef4444",
    "#64748b",
  ];

  async function loadDashboard() {
    try {
      const res = await App.apiRequest("/api/dashboard");
      const { summary, monthly_comparison, expense_by_category, recent_transactions } = res.data;

      document.getElementById("kpiIncome").textContent = App.formatCurrency(summary.total_income);
      document.getElementById("kpiExpenses").textContent = App.formatCurrency(summary.total_expenses);

      const balanceEl = document.getElementById("kpiBalance");
      balanceEl.textContent = App.formatCurrency(summary.current_balance);
      balanceEl.classList.toggle("income", summary.current_balance > 0);
      balanceEl.classList.toggle("expense", summary.current_balance < 0);

      document.getElementById("kpiCount").textContent = String(summary.transaction_count);

      renderMonthlyChart(monthly_comparison);
      renderCategoryChart(expense_by_category);
      renderRecentTransactions(recent_transactions);
    } catch (err) {
      App.showToast(err.message || "Failed to load dashboard.", "error");
    }
  }

  function renderMonthlyChart(items) {
    const wrapper = document.getElementById("monthlyChartWrapper");
    const empty = document.getElementById("monthlyChartEmpty");

    if (!items || items.length === 0) {
      wrapper.hidden = true;
      empty.hidden = false;
      if (monthlyChart) {
        monthlyChart.destroy();
        monthlyChart = null;
      }
      return;
    }

    wrapper.hidden = false;
    empty.hidden = true;

    const labels = items.map((i) => App.formatMonth(i.month));
    const incomeData = items.map((i) => i.income);
    const expenseData = items.map((i) => i.expense);

    if (monthlyChart) monthlyChart.destroy();
    const ctx = document.getElementById("monthlyComparisonChart").getContext("2d");
    monthlyChart = new Chart(ctx, {
      type: "bar",
      data: {
        labels,
        datasets: [
          {
            label: "Income",
            data: incomeData,
            backgroundColor: "#10b981",
            borderRadius: 6,
          },
          {
            label: "Expenses",
            data: expenseData,
            backgroundColor: "#112d4e",
            borderRadius: 6,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { position: "top" },
        },
        scales: {
          y: {
            beginAtZero: true,
            ticks: {
              callback: (val) => "$" + val.toLocaleString(),
            },
          },
        },
      },
    });
  }

  function renderCategoryChart(items) {
    const wrapper = document.getElementById("categoryChartWrapper");
    const empty = document.getElementById("categoryChartEmpty");

    if (!items || items.length === 0) {
      wrapper.hidden = true;
      empty.hidden = false;
      if (categoryChart) {
        categoryChart.destroy();
        categoryChart = null;
      }
      return;
    }

    wrapper.hidden = false;
    empty.hidden = true;

    const labels = items.map((i) => i.category);
    const values = items.map((i) => i.total);

    if (categoryChart) categoryChart.destroy();
    const ctx = document.getElementById("categoryPieChart").getContext("2d");
    categoryChart = new Chart(ctx, {
      type: "doughnut",
      data: {
        labels,
        datasets: [
          {
            data: values,
            backgroundColor: labels.map((_, idx) => CHART_COLORS[idx % CHART_COLORS.length]),
            borderWidth: 2,
            borderColor: "#ffffff",
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            position: "bottom",
            labels: { boxWidth: 12, padding: 14 },
          },
        },
      },
    });
  }

  function renderRecentTransactions(rows) {
    const loading = document.getElementById("recentLoading");
    const empty = document.getElementById("recentEmpty");
    const wrapper = document.getElementById("recentTableWrapper");
    const tbody = document.getElementById("recentTransactionsBody");

    loading.hidden = true;

    if (!rows || rows.length === 0) {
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
            <td><strong>${App.escapeHtml(tx.category)}</strong></td>
            <td>${App.escapeHtml(tx.description || "—")}</td>
            <td><span class="badge ${badgeClass}">${isIncome ? "Income" : "Expense"}</span></td>
            <td class="text-right ${amountClass}">${sign}${App.formatCurrency(tx.amount)}</td>
          </tr>
        `;
      })
      .join("");
  }

  async function loadCategories() {
    try {
      const res = await App.apiRequest("/api/categories");
      allCategories = res.data || [];
      populateQuickCategoryOptions("expense");
    } catch (err) {
      App.showToast("Could not load categories.", "error");
    }
  }

  function populateQuickCategoryOptions(type) {
    const select = document.getElementById("quickCategory");
    const filtered = allCategories.filter((c) => c.type === type);
    select.innerHTML = filtered
      .map((c) => `<option value="${App.escapeHtml(c.name)}">${App.escapeHtml(c.name)}</option>`)
      .join("");
  }

  function initQuickModal() {
    const modal = document.getElementById("quickTxModal");
    const openBtn = document.getElementById("quickAddBtn");
    const closeBtn = document.getElementById("closeQuickTxModal");
    const cancelBtn = document.getElementById("cancelQuickTxBtn");
    const form = document.getElementById("quickTxForm");
    const errorBox = document.getElementById("quickTxError");
    const dateInput = document.getElementById("quickDate");

    const closeModal = () => {
      modal.hidden = true;
      errorBox.hidden = true;
    };

    openBtn.addEventListener("click", () => {
      form.reset();
      dateInput.value = App.todayISO();
      populateQuickCategoryOptions("expense");
      errorBox.hidden = true;
      modal.hidden = false;
    });

    closeBtn.addEventListener("click", closeModal);
    cancelBtn.addEventListener("click", closeModal);
    modal.addEventListener("click", (e) => {
      if (e.target === modal) closeModal();
    });

    form.querySelectorAll('input[name="type"]').forEach((radio) => {
      radio.addEventListener("change", (e) => {
        populateQuickCategoryOptions(e.target.value);
      });
    });

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      errorBox.hidden = true;

      const type = form.querySelector('input[name="type"]:checked').value;
      const amount = parseFloat(document.getElementById("quickAmount").value);
      const date = dateInput.value;
      const category = document.getElementById("quickCategory").value;
      const description = document.getElementById("quickDescription").value.trim();

      if (!Number.isFinite(amount) || amount <= 0) {
        errorBox.textContent = "Please enter an amount greater than 0.";
        errorBox.hidden = false;
        return;
      }
      if (!date) {
        errorBox.textContent = "Please select a valid date.";
        errorBox.hidden = false;
        return;
      }

      const saveBtn = document.getElementById("saveQuickTxBtn");
      saveBtn.disabled = true;

      try {
        await App.apiRequest("/api/transactions", {
          method: "POST",
          body: JSON.stringify({ type, amount, category, description, date }),
        });
        closeModal();
        App.showToast("Transaction added successfully.");
        await loadDashboard();
      } catch (err) {
        errorBox.textContent = err.message;
        errorBox.hidden = false;
      } finally {
        saveBtn.disabled = false;
      }
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    loadDashboard();
    loadCategories();
    initQuickModal();
  });
})();
