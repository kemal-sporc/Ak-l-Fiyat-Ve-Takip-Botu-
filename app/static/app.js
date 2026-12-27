/* Frontend interactions for Akıllı Fiyat ve Stok Takip Botu */

function showToast(message, type = "info") {
  const container = document.getElementById("toast-container");
  if (!container) return;

  const colors = {
    success: "bg-emerald-950/95 border-emerald-500/40 text-emerald-200",
    error: "bg-rose-950/95 border-rose-500/40 text-rose-200",
    warning: "bg-amber-950/95 border-amber-500/40 text-amber-200",
    info: "bg-slate-900/95 border-slate-700 text-slate-100",
  };

  const toast = document.createElement("div");
  toast.className = `pointer-events-auto border rounded-xl px-4 py-3 text-sm shadow-xl transition-all duration-300 ${colors[type] || colors.info}`;
  toast.textContent = message;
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
  const addModal = document.getElementById("add-product-modal");
  const openAddBtn = document.getElementById("open-add-modal-btn");
  const closeAddBtn = document.getElementById("close-add-modal-btn");
  const cancelAddBtn = document.getElementById("cancel-add-modal-btn");
  const addForm = document.getElementById("add-product-form");
  const submitAddBtn = document.getElementById("submit-add-btn");

  if (openAddBtn) {
    openAddBtn.addEventListener("click", () => toggleModal(addModal, true));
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

  // Platform filtering
  const filterBtns = document.querySelectorAll(".filter-btn");
  const cards = document.querySelectorAll(".product-card");
  filterBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      const selected = btn.dataset.platform;
      filterBtns.forEach((b) => {
        b.classList.remove("bg-indigo-600", "text-white");
        b.classList.add("bg-slate-800", "text-slate-300");
      });
      btn.classList.add("bg-indigo-600", "text-white");
      btn.classList.remove("bg-slate-800", "text-slate-300");

      cards.forEach((card) => {
        if (selected === "all" || card.dataset.platform === selected) {
          card.classList.remove("hidden");
        } else {
          card.classList.add("hidden");
        }
      });
    });
  });
});

function openEditTargetModal(productId, currentTarget, productName) {
  const editModal = document.getElementById("edit-target-modal");
  document.getElementById("edit-product-id").value = productId;
  document.getElementById("edit-target-input").value = currentTarget !== null ? currentTarget : "";
  document.getElementById("edit-product-name").textContent = productName;
  toggleModal(editModal, true);
}

async function checkProductNow(productId, buttonEl) {
  const originalText = buttonEl.textContent;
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
    showToast("Ürün kontrolü tamamlandı!", "success");
    setTimeout(() => window.location.reload(), 600);
  } catch {
    showToast("Kontrol isteği sırasında hata oluştu.", "error");
  } finally {
    buttonEl.disabled = false;
    buttonEl.textContent = originalText;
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

async function sendTelegramTest(buttonEl) {
  const originalText = buttonEl.textContent;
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
    buttonEl.textContent = originalText;
  }
}
