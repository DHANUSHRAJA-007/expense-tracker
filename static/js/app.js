/**
 * Shared frontend utilities for FinLedger Personal Expense Tracker.
 */

const App = (() => {
  /**
   * Perform a JSON fetch request and unwrap { success, data, message, error }.
   */
  async function apiRequest(url, options = {}) {
    const config = {
      headers: {
        "Content-Type": "application/json",
        ...(options.headers || {}),
      },
      ...options,
    };

    const response = await fetch(url, config);
    const payload = await response.json().catch(() => ({
      success: false,
      error: "Unexpected server response.",
    }));

    if (!response.ok || payload.success === false) {
      throw new Error(payload.error || "Request failed.");
    }
    return payload;
  }

  /**
   * Format a numeric value as USD currency.
   */
  function formatCurrency(value) {
    const num = Number(value) || 0;
    return new Intl.NumberFormat("en-US", {
      style: "currency",
      currency: "USD",
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(num);
  }

  /**
   * Format YYYY-MM-DD into a readable date string.
   */
  function formatDate(dateStr) {
    if (!dateStr) return "";
    const parts = dateStr.split("-");
    if (parts.length !== 3) return dateStr;
    const date = new Date(Number(parts[0]), Number(parts[1]) - 1, Number(parts[2]));
    return date.toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
    });
  }

  /**
   * Format YYYY-MM into "Month Year".
   */
  function formatMonth(monthStr) {
    if (!monthStr) return "";
    const parts = monthStr.split("-");
    if (parts.length !== 2) return monthStr;
    const date = new Date(Number(parts[0]), Number(parts[1]) - 1, 1);
    return date.toLocaleDateString("en-US", { month: "short", year: "numeric" });
  }

  /**
   * Return today's local date in YYYY-MM-DD format.
   */
  function todayISO() {
    const now = new Date();
    const y = now.getFullYear();
    const m = String(now.getMonth() + 1).padStart(2, "0");
    const d = String(now.getDate()).padStart(2, "0");
    return `${y}-${m}-${d}`;
  }

  /**
   * Escape HTML special characters to safely render user input.
   */
  function escapeHtml(text) {
    const str = String(text ?? "");
    return str
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#039;");
  }

  /**
   * Display a temporary toast notification.
   */
  function showToast(message, type = "success") {
    const container = document.getElementById("toastContainer");
    if (!container) return;

    const toast = document.createElement("div");
    toast.className = `toast ${type}`;
    const icon =
      type === "success"
        ? '<i class="fa-solid fa-circle-check text-success"></i>'
        : '<i class="fa-solid fa-circle-exclamation text-danger"></i>';
    toast.innerHTML = `${icon}<span>${escapeHtml(message)}</span>`;
    container.appendChild(toast);

    setTimeout(() => {
      toast.remove();
    }, 3400);
  }

  /**
   * Open the shared confirmation dialog and resolve to true/false.
   */
  function showConfirm({ title = "Confirm Action", message = "Are you sure?", okText = "Delete" } = {}) {
    return new Promise((resolve) => {
      const modal = document.getElementById("confirmModal");
      const titleEl = document.getElementById("confirmModalTitle");
      const msgEl = document.getElementById("confirmModalMessage");
      const okBtn = document.getElementById("confirmOkBtn");
      const cancelBtn = document.getElementById("confirmCancelBtn");
      const cancelX = document.getElementById("confirmCancelX");

      titleEl.innerHTML = `<i class="fa-solid fa-triangle-exclamation text-danger"></i> ${escapeHtml(title)}`;
      msgEl.textContent = message;
      okBtn.textContent = okText;
      modal.hidden = false;

      const cleanup = (result) => {
        modal.hidden = true;
        okBtn.removeEventListener("click", onOk);
        cancelBtn.removeEventListener("click", onCancel);
        cancelX.removeEventListener("click", onCancel);
        modal.removeEventListener("click", onBackdrop);
        resolve(result);
      };

      const onOk = () => cleanup(true);
      const onCancel = () => cleanup(false);
      const onBackdrop = (e) => {
        if (e.target === modal) cleanup(false);
      };

      okBtn.addEventListener("click", onOk);
      cancelBtn.addEventListener("click", onCancel);
      cancelX.addEventListener("click", onCancel);
      modal.addEventListener("click", onBackdrop);
    });
  }

  /**
   * Initialize responsive mobile sidebar toggle.
   */
  function initSidebar() {
    const sidebar = document.getElementById("sidebar");
    const backdrop = document.getElementById("sidebarBackdrop");
    const openBtn = document.getElementById("openSidebarBtn");
    const closeBtn = document.getElementById("closeSidebarBtn");

    const toggle = (open) => {
      if (!sidebar || !backdrop) return;
      sidebar.classList.toggle("open", open);
      backdrop.classList.toggle("open", open);
    };

    if (openBtn) openBtn.addEventListener("click", () => toggle(true));
    if (closeBtn) closeBtn.addEventListener("click", () => toggle(false));
    if (backdrop) backdrop.addEventListener("click", () => toggle(false));
  }

  document.addEventListener("DOMContentLoaded", initSidebar);

  return {
    apiRequest,
    formatCurrency,
    formatDate,
    formatMonth,
    todayISO,
    escapeHtml,
    showToast,
    showConfirm,
  };
})();
