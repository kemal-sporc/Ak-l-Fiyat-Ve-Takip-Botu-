/* Frontend interactions for Akıllı Fiyat ve Stok Takip Botu */

let modalChartInstance = null;

function formatTL(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return "-";
  }
  return (
    new Intl.NumberFormat("tr-TR", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(Number(value)) + " TL"
  );
}

function showToast(message, type = "info") {
  const container = document.getElementById("toast-container");
  if (!container) return;

  const styles = {
    success: {
      wrapper:
        "bg-white/95 dark:bg-zinc-900/95 border-emerald-200 dark:border-emerald-500/30 text-slate-800 dark:text-zinc-100",
      iconWrap: "bg-emerald-50 dark:bg-emerald-500/15 text-emerald-600 dark:text-emerald-400",
      icon: `<svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.2"><path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" /></svg>`,
    },
    error: {
      wrapper:
        "bg-white/95 dark:bg-zinc-900/95 border-rose-200 dark:border-rose-500/30 text-slate-800 dark:text-zinc-100",
      iconWrap: "bg-rose-50 dark:bg-rose-500/15 text-rose-600 dark:text-rose-400",
      icon: `<svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.2"><path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" /></svg>`,
    },
    warning: {
      wrapper:
        "bg-white/95 dark:bg-zinc-900/95 border-amber-200 dark:border-amber-500/30 text-slate-800 dark:text-zinc-100",
      iconWrap: "bg-amber-50 dark:bg-amber-500/15 text-amber-600 dark:text-amber-400",
      icon: `<svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.2"><path stroke-linecap="round" stroke-linejoin="round" d="M12 9v2m0 4h.01M10.29 3.86l-7.5 13A1 1 0 003.65 18h16.7a1 1 0 00.86-1.5l-7.5-13a1 1 0 00-1.72 0z" /></svg>`,
    },
    info: {
      wrapper:
        "bg-white/95 dark:bg-zinc-900/95 border-slate-200 dark:border-zinc-700 text-slate-800 dark:text-zinc-100",
      iconWrap: "bg-indigo-50 dark:bg-indigo-500/15 text-indigo-600 dark:text-indigo-400",
      icon: `<svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.2"><path stroke-linecap="round" stroke-linejoin="round" d="M13 16h-1v-4h-1m1-4h.01M12 2a10 10 0 100 20 10 10 0 000-20z" /></svg>`,
    },
  };

  const cfg = styles[type] || styles.info;
  const toast = document.createElement("div");
  toast.className = `toast-enter pointer-events-auto flex items-center gap-3 border backdrop-blur-md rounded-xl px-3.5 py-3 text-sm shadow-lg dark:shadow-2xl transition-all duration-300 ${cfg.wrapper}`;

  const iconEl = document.createElement("span");
  iconEl.className = `w-7 h-7 rounded-lg flex items-center justify-center shrink-0 ${cfg.iconWrap}`;
  iconEl.innerHTML = cfg.icon;

  const msgEl = document.createElement("span");
  msgEl.className = "text-xs sm:text-sm font-medium leading-snug";
  msgEl.textContent = message;

  toast.appendChild(iconEl);
  toast.appendChild(msgEl);
  container.appendChild(toast);

  setTimeout(() => {
    toast.classList.add("opacity-0", "translate-y-2");
    setTimeout(() => toast.remove(), 300);
  }, 3500);
}

function toggleModal(modalEl, open) {
  if (!modalEl) return;
  if (open) {
    modalEl.classList.remove("hidden");
    modalEl.classList.add("flex");
  } else {
    modalEl.classList.add("hidden");
    modalEl.classList.remove("flex");
  }
}

document.addEventListener("DOMContentLoaded", () => {
  // Mobile Sidebar Drawer
  const sidebar = document.getElementById("portal-sidebar");
  const sidebarBackdrop = document.getElementById("sidebar-backdrop");
  const openSidebarBtn = document.getElementById("open-sidebar-btn");
  const closeSidebarBtn = document.getElementById("close-sidebar-btn");

  function setSidebarOpen(open) {
    if (!sidebar || !sidebarBackdrop) return;
    if (open) {
      sidebar.classList.remove("-translate-x-full");
      sidebarBackdrop.classList.remove("hidden");
    } else {
      sidebar.classList.add("-translate-x-full");
      sidebarBackdrop.classList.add("hidden");
    }
  }

  if (openSidebarBtn) {
    openSidebarBtn.addEventListener("click", () => setSidebarOpen(true));
  }
  if (closeSidebarBtn) {
    closeSidebarBtn.addEventListener("click", () => setSidebarOpen(false));
  }
  if (sidebarBackdrop) {
    sidebarBackdrop.addEventListener("click", () => setSidebarOpen(false));
  }

  // Theme toggle
  const themeToggleBtn = document.getElementById("theme-toggle-btn");
  if (themeToggleBtn) {
    themeToggleBtn.addEventListener("click", () => {
      const isDark = document.documentElement.classList.toggle("dark");
      try {
        localStorage.setItem("theme", isDark ? "dark" : "light");
      } catch (e) {}
      window.dispatchEvent(new CustomEvent("themechange", { detail: { isDark } }));
    });
  }

  // Add product modal
  const addModal = document.getElementById("add-product-modal");
  const openAddBtn = document.getElementById("open-add-modal-btn");
  const closeAddBtn = document.getElementById("close-add-modal-btn");
  const cancelAddBtn = document.getElementById("cancel-add-modal-btn");
  const addForm = document.getElementById("add-product-form");
  const submitAddBtn = document.getElementById("submit-add-btn");

  if (openAddBtn) {
    openAddBtn.addEventListener("click", () => {
      if (addModal) {
        toggleModal(addModal, true);
        const urlInput = document.getElementById("product-url");
        if (urlInput) setTimeout(() => urlInput.focus(), 50);
      } else {
        window.location.href = "/?add=1";
      }
    });
  }

  if (addModal && new URLSearchParams(window.location.search).get("add") === "1") {
    toggleModal(addModal, true);
    window.history.replaceState({}, "", "/");
  }

  if (closeAddBtn) {
    closeAddBtn.addEventListener("click", () => toggleModal(addModal, false));
  }
  if (cancelAddBtn) {
    cancelAddBtn.addEventListener("click", () => toggleModal(addModal, false));
  }

  if (addForm) {
    addForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const urlInput = document.getElementById("product-url");
      const targetInput = document.getElementById("product-target-price");

      const payload = {
        url: urlInput.value.trim(),
        target_price: targetInput.value ? parseFloat(targetInput.value) : null,
      };

      submitAddBtn.disabled = true;
      const originalText = submitAddBtn.textContent;
      submitAddBtn.textContent = "Taranıyor...";

      try {
        const res = await fetch("/api/products", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        const data = await res.json();

        if (!res.ok) {
          showToast(data.detail || "Ürün eklenemedi.", "error");
          return;
        }

        if (data.scrape_warning) {
          showToast(`Ürün eklendi ancak uyarı var: ${data.scrape_warning}`, "warning");
        } else {
          showToast("Ürün başarıyla takibe alındı!", "success");
        }
        toggleModal(addModal, false);
        setTimeout(() => window.location.reload(), 650);
      } catch (err) {
        showToast("Sunucuya bağlanırken hata oluştu.", "error");
      } finally {
        submitAddBtn.disabled = false;
        submitAddBtn.textContent = originalText;
      }
    });
  }

  // Edit target price modal
  const editModal = document.getElementById("edit-target-modal");
  const closeEditBtn = document.getElementById("close-edit-modal-btn");
  const cancelEditBtn = document.getElementById("cancel-edit-modal-btn");
  const editForm = document.getElementById("edit-target-form");

  if (closeEditBtn) {
    closeEditBtn.addEventListener("click", () => toggleModal(editModal, false));
  }
  if (cancelEditBtn) {
    cancelEditBtn.addEventListener("click", () => toggleModal(editModal, false));
  }

  if (editForm) {
    editForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const productId = document.getElementById("edit-product-id").value;
      const targetVal = document.getElementById("edit-target-input").value;
      const submitBtn = document.getElementById("submit-edit-btn");

      submitBtn.disabled = true;
      try {
        const res = await fetch(`/api/products/${productId}`, {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            target_price: targetVal ? parseFloat(targetVal) : null,
          }),
        });
        const data = await res.json();
        if (!res.ok) {
          showToast(data.detail || "Hedef fiyat güncellenemedi.", "error");
          return;
        }
        showToast("Hedef fiyat güncellendi.", "success");
        toggleModal(editModal, false);
        setTimeout(() => window.location.reload(), 500);
      } catch {
        showToast("Güncelleme sırasında bağlantı hatası oluştu.", "error");
      } finally {
        submitBtn.disabled = false;
      }
    });
  }

  // Chart modal close handlers
  const chartModal = document.getElementById("chart-modal");
  const closeChartBtn = document.getElementById("close-chart-modal-btn");
  if (closeChartBtn) {
    closeChartBtn.addEventListener("click", () => toggleModal(chartModal, false));
  }

  // Close modals on backdrop click or Escape
  [addModal, editModal, chartModal].forEach((modal) => {
    if (!modal) return;
    modal.addEventListener("click", (e) => {
      if (e.target === modal) toggleModal(modal, false);
    });
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      [addModal, editModal, chartModal].forEach((modal) => toggleModal(modal, false));
    }
  });

  // Instant DOM Filtering, Search, Sidebar Views & Sorting
  const filterBtns = document.querySelectorAll(".filter-btn");
  const searchInput = document.getElementById("product-search-input");
  const topbarSearchInput = document.getElementById("topbar-search-input");
  const sortSelect = document.getElementById("product-sort-select");
  const productGrid = document.getElementById("product-grid");
  const filterEmptyState = document.getElementById("filter-empty-state");
  const activeViewPill = document.getElementById("active-view-pill");
  const activeViewLabel = document.getElementById("active-view-label");
  const resetViewBtn = document.getElementById("reset-view-btn");
  const sidebarNavLinks = document.querySelectorAll(".sidebar-nav-link");

  let selectedPlatform = "all";
  let selectedView = "all"; // 'all' | 'deals' | 'cross-platform'
  let searchQuery = "";
  let sortBy = "newest";

  const activeFilterClasses = [
    "bg-indigo-600",
    "text-white",
    "shadow-xs",
    "shadow-indigo-600/20",
  ];
  const inactiveFilterClasses = [
    "bg-slate-100",
    "text-slate-600",
    "hover:bg-slate-200",
    "hover:text-slate-900",
    "dark:bg-zinc-800",
    "dark:text-zinc-300",
    "dark:hover:bg-zinc-700",
    "dark:hover:text-white",
  ];

  const sidebarActiveClasses = [
    "bg-indigo-600",
    "text-white",
    "shadow-md",
    "shadow-indigo-600/25",
  ];
  const sidebarInactiveClasses = [
    "text-slate-300",
    "hover:bg-slate-800/70",
    "hover:text-white",
  ];

  function setSidebarActive(navKey) {
    sidebarNavLinks.forEach((link) => {
      if (link.dataset.sidebarNav === navKey) {
        link.classList.add(...sidebarActiveClasses);
        link.classList.remove(...sidebarInactiveClasses);
      } else {
        link.classList.remove(...sidebarActiveClasses);
        link.classList.add(...sidebarInactiveClasses);
      }
    });
  }

  function applyFilterAndSort() {
    if (!productGrid) return;
    const cards = Array.from(productGrid.querySelectorAll(".product-card"));

    cards.sort((a, b) => {
      if (sortBy === "cheapest") {
        return Number(a.dataset.price) - Number(b.dataset.price);
      }
      if (sortBy === "closest_target") {
        return Number(a.dataset.targetDiff) - Number(b.dataset.targetDiff);
      }
      return Number(a.dataset.created) - Number(b.dataset.created);
    });

    let visibleCount = 0;
    cards.forEach((card) => {
      productGrid.appendChild(card);
      const matchesPlatform =
        selectedPlatform === "all" || card.dataset.platform === selectedPlatform;
      const cardName = card.dataset.name || "";
      const matchesSearch = !searchQuery || cardName.includes(searchQuery);
      const matchesView =
        selectedView === "all" ||
        (selectedView === "deals" && card.dataset.belowTarget === "true") ||
        (selectedView === "cross-platform" && card.dataset.hasOffers === "true");

      if (matchesPlatform && matchesSearch && matchesView) {
        card.classList.remove("hidden");
        visibleCount += 1;
      } else {
        card.classList.add("hidden");
      }
    });

    if (activeViewPill && activeViewLabel) {
      if (selectedView === "deals") {
        activeViewLabel.textContent = "Fırsatlar (Hedef Altında)";
        activeViewPill.classList.remove("hidden");
        activeViewPill.classList.add("inline-flex");
      } else if (selectedView === "cross-platform") {
        activeViewLabel.textContent = "Çapraz Platform";
        activeViewPill.classList.remove("hidden");
        activeViewPill.classList.add("inline-flex");
      } else {
        activeViewPill.classList.add("hidden");
        activeViewPill.classList.remove("inline-flex");
      }
    }

    if (filterEmptyState) {
      if (visibleCount === 0 && cards.length > 0) {
        filterEmptyState.classList.remove("hidden");
      } else {
        filterEmptyState.classList.add("hidden");
      }
    }
  }

  function syncSearchInputs(val) {
    searchQuery = val.trim().toLowerCase();
    if (searchInput && searchInput.value !== val) searchInput.value = val;
    if (topbarSearchInput && topbarSearchInput.value !== val) {
      topbarSearchInput.value = val;
    }
    applyFilterAndSort();
  }

  filterBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      selectedPlatform = btn.dataset.platform || "all";
      filterBtns.forEach((b) => {
        b.classList.remove(...activeFilterClasses);
        b.classList.add(...inactiveFilterClasses);
      });
      btn.classList.add(...activeFilterClasses);
      btn.classList.remove(...inactiveFilterClasses);
      applyFilterAndSort();
    });
  });

  if (searchInput) {
    searchInput.addEventListener("input", (e) => syncSearchInputs(e.target.value));
  }

  if (topbarSearchInput) {
    topbarSearchInput.addEventListener("input", (e) => {
      if (productGrid) {
        syncSearchInputs(e.target.value);
      }
    });
    topbarSearchInput.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !productGrid) {
        const q = e.target.value.trim();
        window.location.href = q ? `/?q=${encodeURIComponent(q)}` : "/";
      }
    });
  }

  if (resetViewBtn) {
    resetViewBtn.addEventListener("click", () => {
      selectedView = "all";
      setSidebarActive("dashboard");
      applyFilterAndSort();
    });
  }

  if (sortSelect) {
    sortSelect.addEventListener("change", (e) => {
      sortBy = e.target.value;
      applyFilterAndSort();
    });
  }

  // Handle sidebar clicks smoothly on dashboard
  if (productGrid) {
    sidebarNavLinks.forEach((link) => {
      const navKey = link.dataset.sidebarNav;
      if (!navKey || navKey === "settings") return;

      link.addEventListener("click", (e) => {
        e.preventDefault();
        setSidebarOpen(false);
        setSidebarActive(navKey);

        if (navKey === "dashboard" || navKey === "all-products") {
          selectedView = "all";
          applyFilterAndSort();
          if (navKey === "all-products") {
            document.getElementById("products")?.scrollIntoView({ behavior: "smooth" });
          } else {
            window.scrollTo({ top: 0, behavior: "smooth" });
          }
        } else if (navKey === "deals") {
          selectedView = "deals";
          applyFilterAndSort();
          document.getElementById("products")?.scrollIntoView({ behavior: "smooth" });
        } else if (navKey === "cross-platform") {
          selectedView = "cross-platform";
          applyFilterAndSort();
          document.getElementById("products")?.scrollIntoView({ behavior: "smooth" });
        } else if (navKey === "history" || navKey === "notifications") {
          document.getElementById("audit-log")?.scrollIntoView({ behavior: "smooth" });
        }
      });
    });

    // Apply ?q= or #hash on initial load
    const urlParams = new URLSearchParams(window.location.search);
    const initialQ = urlParams.get("q");
    if (initialQ) {
      syncSearchInputs(initialQ);
    }

    const hash = window.location.hash;
    if (hash === "#deals") {
      selectedView = "deals";
      setSidebarActive("deals");
      applyFilterAndSort();
    } else if (hash === "#cross-platform") {
      selectedView = "cross-platform";
      setSidebarActive("cross-platform");
      applyFilterAndSort();
    }
  }
});

function openEditTargetModal(productId, currentTarget, productName) {
  const editModal = document.getElementById("edit-target-modal");
  document.getElementById("edit-product-id").value = productId;
  document.getElementById("edit-target-input").value =
    currentTarget !== null ? currentTarget : "";
  document.getElementById("edit-product-name").textContent = productName;
  toggleModal(editModal, true);
}

async function openChartModal(productId, productName) {
  const chartModal = document.getElementById("chart-modal");
  if (!chartModal) {
    window.location.href = `/products/${productId}`;
    return;
  }

  document.getElementById("chart-modal-product-name").textContent = productName;
  document.getElementById("chart-modal-detail-link").href = `/products/${productId}`;
  document.getElementById("chart-stat-min").textContent = "...";
  document.getElementById("chart-stat-avg").textContent = "...";
  document.getElementById("chart-stat-max").textContent = "...";

  const timelineEl = document.getElementById("chart-modal-timeline");
  const emptyChartEl = document.getElementById("chart-modal-empty");
  timelineEl.innerHTML =
    '<p class="text-xs text-slate-400 dark:text-zinc-500 py-2">Yükleniyor...</p>';
  emptyChartEl.classList.add("hidden");

  toggleModal(chartModal, true);

  try {
    const [histRes, analyticsRes] = await Promise.all([
      fetch(`/api/products/${productId}/history`),
      fetch(`/api/products/${productId}/analytics`),
    ]);

    const history = histRes.ok ? await histRes.json() : [];
    const analytics = analyticsRes.ok ? await analyticsRes.json() : null;

    if (analytics) {
      document.getElementById("chart-stat-min").textContent = formatTL(analytics.min_price);
      document.getElementById("chart-stat-avg").textContent = formatTL(analytics.avg_price);
      document.getElementById("chart-stat-max").textContent = formatTL(analytics.max_price);

      if (Array.isArray(analytics.changes) && analytics.changes.length > 0) {
        timelineEl.innerHTML = analytics.changes
          .map((item) => {
            const isDrop = item.direction === "drop";
            const badgeClass = isDrop
              ? "bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-500/10 dark:text-emerald-300 dark:border-emerald-500/25"
              : "bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-500/10 dark:text-rose-300 dark:border-rose-500/25";
            const diffSign = item.diff_amount > 0 ? "+" : "-";
            const pctStr = Math.abs(item.diff_percent).toFixed(1).replace(".", ",");
            return `
              <div class="flex items-center justify-between gap-3 rounded-xl border border-slate-200/80 dark:border-zinc-800 bg-slate-50/70 dark:bg-zinc-950/60 px-3 py-2 text-xs">
                <div class="min-w-0">
                  <p class="text-slate-700 dark:text-zinc-300 font-medium tabular-nums truncate">${item.from_date_str} &rarr; ${item.to_date_str}</p>
                  <p class="text-slate-500 dark:text-zinc-400 tabular-nums mt-0.5">${formatTL(item.old_price)} &rarr; <strong class="text-slate-800 dark:text-zinc-100">${formatTL(item.new_price)}</strong></p>
                </div>
                <span class="px-2 py-0.5 rounded-full border text-[11px] font-semibold tabular-nums shrink-0 ${badgeClass}">
                  ${diffSign}%${pctStr}
                </span>
              </div>
            `;
          })
          .join("");
      } else {
        timelineEl.innerHTML =
          '<p class="text-xs text-slate-500 dark:text-zinc-400 py-2">Henüz fiyat değişimi kaydedilmedi.</p>';
      }
    }

    if (modalChartInstance) {
      modalChartInstance.destroy();
      modalChartInstance = null;
    }

    const canvas = document.getElementById("modalPriceChart");
    if (!history || history.length === 0) {
      emptyChartEl.classList.remove("hidden");
      return;
    }

    const labels = history.map((row) => {
      const d = new Date(row.recorded_at);
      return d.toLocaleDateString("tr-TR", {
        day: "2-digit",
        month: "2-digit",
        hour: "2-digit",
        minute: "2-digit",
      });
    });
    const prices = history.map((row) => row.price);
    const isDark = document.documentElement.classList.contains("dark");

    modalChartInstance = new Chart(canvas.getContext("2d"), {
      type: "line",
      data: {
        labels,
        datasets: [
          {
            label: "Fiyat (TL)",
            data: prices,
            borderColor: "#6366f1",
            backgroundColor: "rgba(99, 102, 241, 0.14)",
            borderWidth: 2,
            pointRadius: 3,
            pointBackgroundColor: "#6366f1",
            fill: true,
            tension: 0.25,
            spanGaps: true,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
        },
        scales: {
          x: {
            ticks: { color: isDark ? "#a1a1aa" : "#64748b", maxTicksLimit: 6 },
            grid: { color: isDark ? "rgba(161,161,170,0.08)" : "rgba(100,116,139,0.12)" },
          },
          y: {
            ticks: { color: isDark ? "#a1a1aa" : "#64748b" },
            grid: { color: isDark ? "rgba(161,161,170,0.08)" : "rgba(100,116,139,0.12)" },
          },
        },
      },
    });
  } catch (err) {
    showToast("Grafik verileri yüklenirken hata oluştu.", "error");
    timelineEl.innerHTML =
      '<p class="text-xs text-rose-500 py-2">Veriler yüklenemedi.</p>';
  }
}

async function checkProductNow(productId, buttonEl) {
  const originalHtml = buttonEl.innerHTML;
  buttonEl.disabled = true;
  buttonEl.textContent = "Kontrol ediliyor...";

  try {
    const res = await fetch(`/api/products/${productId}/check`, {
      method: "POST",
    });
    const data = await res.json();
    if (!res.ok || data.ok === false) {
      showToast(data.error || data.detail || "Kontrol başarısız.", "warning");
      return;
    }
    const statusMsg = data.alert_status_message
      ? ` ${data.alert_status_message}`
      : "";
    const toastType = data.alert_error ? "warning" : "success";
    showToast(`Ürün kontrolü tamamlandı!${statusMsg}`, toastType);
    setTimeout(() => window.location.reload(), 900);
  } catch {
    showToast("Kontrol isteği sırasında hata oluştu.", "error");
  } finally {
    buttonEl.disabled = false;
    buttonEl.innerHTML = originalHtml;
  }
}

async function compareProductNow(productId, buttonEl) {
  const originalHtml = buttonEl.innerHTML;
  buttonEl.disabled = true;
  buttonEl.textContent = "Aranıyor...";

  try {
    const res = await fetch(`/api/products/${productId}/compare`, {
      method: "POST",
    });
    const data = await res.json();
    if (!res.ok) {
      showToast(data.detail || "Karşılaştırma başarısız.", "error");
      return;
    }
    if (Array.isArray(data) && data.length > 0) {
      showToast(`${data.length} sitede fiyat bulundu!`, "success");
    } else {
      showToast("Diğer sitelerde eşleşen fiyat bulunamadı.", "info");
    }
    setTimeout(() => window.location.reload(), 650);
  } catch {
    showToast("Karşılaştırma isteği sırasında hata oluştu.", "error");
  } finally {
    buttonEl.disabled = false;
    buttonEl.innerHTML = originalHtml;
  }
}

async function deleteProduct(productId, buttonEl) {
  if (!confirm("Bu ürünü ve tüm fiyat geçmişini silmek istediğinize emin misiniz?")) {
    return;
  }
  buttonEl.disabled = true;
  try {
    const res = await fetch(`/api/products/${productId}`, {
      method: "DELETE",
    });
    if (!res.ok) {
      const data = await res.json();
      showToast(data.detail || "Ürün silinemedi.", "error");
      return;
    }
    showToast("Ürün silindi.", "success");
    const card = buttonEl.closest(".product-card");
    if (card) {
      card.remove();
    }
    setTimeout(() => window.location.reload(), 500);
  } catch {
    showToast("Silme işlemi sırasında hata oluştu.", "error");
    buttonEl.disabled = false;
  }
}

async function sendProductTestNotification(productId, buttonEl) {
  const originalHtml = buttonEl.innerHTML;
  buttonEl.disabled = true;

  try {
    const res = await fetch(`/api/products/${productId}/test-notification`, {
      method: "POST",
    });
    const data = await res.json();
    if (data.ok) {
      showToast(data.message || "Telegram bildirimi gönderildi.", "success");
    } else {
      showToast(data.message || "Telegram bildirimi gönderilemedi.", "error");
    }
    setTimeout(() => window.location.reload(), 900);
  } catch {
    showToast("Test bildirimi isteği sırasında bağlantı hatası oluştu.", "error");
  } finally {
    buttonEl.disabled = false;
    buttonEl.innerHTML = originalHtml;
  }
}

async function sendTelegramTest(buttonEl) {
  const originalHtml = buttonEl.innerHTML;
  buttonEl.disabled = true;
  buttonEl.textContent = "Gönderiliyor...";

  try {
    const res = await fetch("/api/telegram/test", { method: "POST" });
    const data = await res.json();
    if (data.ok) {
      showToast(data.message || "Test mesajı gönderildi!", "success");
    } else {
      showToast(data.message || "Telegram mesajı gönderilemedi.", "error");
    }
  } catch {
    showToast("Test isteği sırasında bağlantı hatası oluştu.", "error");
  } finally {
    buttonEl.disabled = false;
    buttonEl.innerHTML = originalHtml;
  }
}
