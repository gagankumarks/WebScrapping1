// ScraperX — main.js

// Auto-dismiss flash messages after 5s
document.querySelectorAll(".flash").forEach(el => {
  setTimeout(() => el.remove(), 5000);
});

// Animate stat values on load
function animateCounters() {
  document.querySelectorAll(".stat-value").forEach(el => {
    const raw = el.textContent.trim();
    const num = parseInt(raw);
    if (isNaN(num)) return;
    let start = 0;
    const duration = 800;
    const step = Math.ceil(num / (duration / 16));
    const timer = setInterval(() => {
      start = Math.min(start + step, num);
      el.textContent = start;
      if (start >= num) clearInterval(timer);
    }, 16);
  });
}
animateCounters();

// Source bars animate in
document.querySelectorAll(".source-bar").forEach(bar => {
  const target = bar.style.width;
  bar.style.width = "0%";
  setTimeout(() => { bar.style.width = target; }, 300);
});

// Product card entrance animation
const cards = document.querySelectorAll(".product-card");
if (cards.length > 0) {
  cards.forEach((card, i) => {
    card.style.opacity = "0";
    card.style.transform = "translateY(16px)";
    setTimeout(() => {
      card.style.transition = "opacity 0.4s ease, transform 0.4s ease";
      card.style.opacity = "1";
      card.style.transform = "translateY(0)";
    }, i * 40);
  });
}

// Search live preview (debounced)
const searchInput = document.getElementById("search-input");
let debounceTimer;
if (searchInput) {
  searchInput.addEventListener("input", () => {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(() => {
      // highlight matching titles
      const q = searchInput.value.toLowerCase().trim();
      document.querySelectorAll(".card-title").forEach(el => {
        const text = el.textContent;
        if (!q) { el.innerHTML = text; return; }
        const escaped = q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
        el.innerHTML = text.replace(new RegExp(`(${escaped})`, "gi"),
          '<mark style="background:rgba(124,58,237,0.35);color:#fff;border-radius:3px;">$1</mark>');
      });
    }, 250);
  });
}
