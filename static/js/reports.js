/**
 * Reports page logic: monthly summaries, category breakdown, date-wise history, charts, and CSV export.
 */

(() => {
  let monthlyChart = null;
  let categoryChart = null;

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

  function buildFilterQuery() {
    const params = new URLSearchParams();
    const month = document.getElementById("reportMonth").value;
    const startDate = document.getElementById("reportStartDate").value;
    const endDate = document.getElementById("reportEndDate").value;

    if (month) params.set("month", month);
    if (startDate) params.set("start_date", startDate);
    if (endDate) params.set("end_date", endDate);
    return params.toString();
  }

  async function loadReports() {
    const query = buildFilterQuery();
    const url = query ? `/api/reports?${query}` : "/api/reports";

    try {
      const res = await App.apiRequest(url);
      const { totals, monthly_summary, category_breakdown, transactions } = res.data;

      document.getElementById("reportIncome").textContent = App.formatCurrency(totals.total_income);
      document.getElementById("reportExpense").textContent = App.formatCurrency(totals.total_expense);

      const netEl = document.getElementById("reportNet");
      netEl.textContent = App.formatCurrency(totals.net_balance);
      netEl.classList.toggle("income", totals.net_balance > 0);
      netEl.classList.toggle("expense", totals.net_balance < 0);

      renderMonthlyChart(monthly_summary);
      renderCategoryChart(category_breakdown);
      renderMonthlyTable(monthly_summary);
      renderCategoryTable(category_breakdown);
      renderHistoryTable(transactions);
    } catch (err) {
      App.showToast(err.message || "Failed to load reports.", "error");
    }
  }

  function renderMonthlyChart(items) {
    const wrap = document.getElementById("reportMonthlyChartWrap");
    const empty = document.getElementById("reportMonthlyChartEmpty");

    if (!items || items.length === 0) {
      wrap.hidden = true;
      empty.hidden = false;
      if (monthlyChart) {
        monthlyChart.destroy();
        monthlyChart = null;
      }
      return;
    }

    wrap.hidden = false;
    empty.hidden = true;

    // Show chronological order in chart
    const ordered = [...items].reverse();
    if (monthlyChart) monthlyChart.destroy();
    const ctx = document.getElementById("reportMonthlyChart").getContext("2d");
    monthlyChart = new Chart(ctx, {
      type: "bar",
      data: {
        labels: ordered.map((r) => App.formatMonth(r.month)),
        datasets: [
          {
            label: "Income",
            data: ordered.map((r) => r.total_income),
            backgroundColor: "#10b981",
            borderRadius: 6,
          },
          {
            label: "Expenses",
            data: ordered.map((r) => r.total_expense),
            backgroundColor: "#112d4e",
            borderRadius: 6,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          y: {
            beginAtZero: true,
            ticks: { callback: (val) => "$" + val.toLocaleString() },
          },
        },
      },
    });
  }

  function renderCategoryChart(items) {
    const wrap = document.getElementById("reportCatChartWrap");
    const empty = document.getElementById("reportCatChartEmpty");

    if (!items || items.length === 0) {
      wrap.hidden = true;
      empty.hidden = false;
      if (categoryChart) {
        categoryChart.destroy();
        categoryChart = null;
      }
      return;
    }

    wrap.hidden = false;
    empty.hidden = true;

    if (categoryChart) categoryChart.destroy();
    const ctx = document.getElementById("reportCategoryChart").getContext("2d");
    categoryChart = new Chart(ctx, {
      type: "pie",
      data: {
        labels: items.map((i) => i.category),
        datasets: [
          {
            data: items.map((i) => i.total),
            backgroundColor: items.map((_, idx) => CHART_COLORS[idx % CHART_COLORS.length]),
            borderWidth: 2,
            borderColor: "#ffffff",
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { position: "bottom", labels: { boxWidth: 12, padding: 14 } },
        },
      },
    });
  }

  function renderMonthlyTable(items) {
    const empty = document.getElementById("monthlySummaryEmpty");
    const wrap = document.getElementById("monthlySummaryTableWrap");
    const tbody = document.getElementById("monthlySummaryBody");

    if (!items || items.length === 0) {
      empty.hidden = false;
      wrap.hidden = true;
      tbody.innerHTML = "";
      return;
    }

    empty.hidden = true;
    wrap.hidden = false;

    tbody.innerHTML = items
      .map((row) => {
        const netClass = row.net_savings >= 0 ? "amount-income" : "amount-expense";
        return `
          <tr>
            <td><strong>${App.escapeHtml(App.formatMonth(row.month))}</strong></td>
            <td class="text-right amount-income">${App.formatCurrency(row.total_income)}</td>
            <td class="text-right amount-expense">${App.formatCurrency(row.total_expense)}</td>
            <td class="text-right ${netClass}">${App.formatCurrency(row.net_savings)}</td>
          </tr>
        `;
      })
      .join("");
  }

  function renderCategoryTable(items) {
    const empty = document.getElementById("catBreakdownEmpty");
    const wrap = document.getElementById("catBreakdownTableWrap");
    const tbody = document.getElementById("catBreakdownBody");

    if (!items || items.length === 0) {
      empty.hidden = false;
      wrap.hidden = true;
      tbody.innerHTML = "";
      return;
    }

    empty.hidden = true;
    wrap.hidden = false;

    tbody.innerHTML = items
      .map(
        (row) => `
        <tr>
          <td><strong>${App.escapeHtml(row.category)}</strong></td>
          <td style="min-width: 140px;">
            <div style="display:flex; align-items:center; gap:8px;">
              <div class="progress-track">
                <div class="progress-fill" style="width:${row.percentage}%"></div>
              </div>
              <span style="font-size:12px; color:#475569; min-width:38px;">${row.percentage}%</span>
            </div>
          </td>
          <td class="text-right"><strong>${App.formatCurrency(row.total)}</strong></td>
        </tr>
      `
      )
      .join("");
  }

  function renderHistoryTable(rows) {
    const empty = document.getElementById("reportHistoryEmpty");
    const wrap = document.getElementById("reportHistoryTableWrap");
    const tbody = document.getElementById("reportHistoryBody");
    const badge = document.getElementById("reportHistoryCount");

    badge.textContent = `${rows.length} ${rows.length === 1 ? "record" : "records"}`;

    if (!rows || rows.length === 0) {
      empty.hidden = false;
      wrap.hidden = true;
      tbody.innerHTML = "";
      return;
    }

    empty.hidden = true;
    wrap.hidden = false;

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
          </tr>
        `;
      })
      .join("");
  }

  function bindEvents() {
    const monthEl = document.getElementById("reportMonth");
    const startEl = document.getElementById("reportStartDate");
    const endEl = document.getElementById("reportEndDate");

    monthEl.addEventListener("change", () => {
      if (monthEl.value) {
        startEl.value = "";
        endEl.value = "";
      }
      loadReports();
    });

    [startEl, endEl].forEach((el) => {
      el.addEventListener("change", () => {
        if (el.value) monthEl.value = "";
        loadReports();
      });
    });

    document.getElementById("clearReportFiltersBtn").addEventListener("click", () => {
      monthEl.value = "";
      startEl.value = "";
      endEl.value = "";
      loadReports();
    });

    document.getElementById("exportCsvBtn").addEventListener("click", () => {
      const query = buildFilterQuery();
      const url = query ? `/api/export?${query}` : "/api/export";
      window.location.href = url;
      App.showToast("Exporting transactions to CSV...");
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    bindEvents();
    loadReports();
  });
})();
