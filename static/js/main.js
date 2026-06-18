/**
 * main.js — Global JavaScript
 * Handles: theme toggle, sidebar collapse, datetime, toast notifications
 */

// ── Theme Toggle ─────────────────────────────────────────────────
const THEME_KEY = 'ewm_theme';

function applyTheme(theme) {
  document.documentElement.setAttribute('data-bs-theme', theme);
  const icon = document.getElementById('themeIcon');
  if (icon) {
    icon.className = theme === 'dark'
      ? 'bi bi-moon-stars-fill'
      : 'bi bi-sun-fill';
  }
  localStorage.setItem(THEME_KEY, theme);
}

// Apply saved theme on load
(function initTheme() {
  const saved = localStorage.getItem(THEME_KEY) || 'dark';
  applyTheme(saved);
})();

document.addEventListener('DOMContentLoaded', () => {

  // Theme toggle button
  const themeToggle = document.getElementById('themeToggle');
  if (themeToggle) {
    themeToggle.addEventListener('click', () => {
      const current = document.documentElement.getAttribute('data-bs-theme');
      applyTheme(current === 'dark' ? 'light' : 'dark');
    });
  }

  // ── Sidebar Toggle ────────────────────────────────────────────
  const sidebar     = document.getElementById('sidebar');
  const mainContent = document.getElementById('mainContent');
  const sidebarToggle = document.getElementById('sidebarToggle');

  if (sidebarToggle && sidebar && mainContent) {
    // Mobile vs desktop toggle
    const isMobile = () => window.innerWidth < 993;

    sidebarToggle.addEventListener('click', () => {
      if (isMobile()) {
        sidebar.classList.toggle('mobile-open');
      } else {
        sidebar.classList.toggle('collapsed');
        mainContent.classList.toggle('expanded');
      }
    });

    // Close sidebar on mobile when clicking outside
    document.addEventListener('click', (e) => {
      if (isMobile() && sidebar.classList.contains('mobile-open')) {
        if (!sidebar.contains(e.target) && !sidebarToggle.contains(e.target)) {
          sidebar.classList.remove('mobile-open');
        }
      }
    });
  }

  // ── Live Date/Time ────────────────────────────────────────────
  const datetimeEl = document.getElementById('datetimeDisplay');
  if (datetimeEl) {
    function updateTime() {
      const now = new Date();
      datetimeEl.textContent = now.toLocaleString('en-US', {
        weekday: 'short',
        month:   'short',
        day:     '2-digit',
        hour:    '2-digit',
        minute:  '2-digit',
      });
    }
    updateTime();
    setInterval(updateTime, 30000);
  }

  // ── Auto-dismiss flash alerts after 5 seconds ─────────────────
  document.querySelectorAll('.flash-alert').forEach(alert => {
    setTimeout(() => {
      const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
      bsAlert.close();
    }, 5000);
  });

});

// ── Toast Notification Helper ─────────────────────────────────────
function showToast(message, type = 'info') {
  const container = document.getElementById('toastContainer');
  if (!container) return;

  const colors = {
    success: '#10b981',
    danger:  '#ef4444',
    warning: '#f59e0b',
    info:    '#06b6d4',
  };

  const icons = {
    success: 'check-circle-fill',
    danger:  'exclamation-triangle-fill',
    warning: 'exclamation-circle-fill',
    info:    'info-circle-fill',
  };

  const id = 'toast_' + Date.now();
  const toastHtml = `
    <div id="${id}" class="toast align-items-center border-0 mb-2"
         style="background: var(--bg-card); border-left: 4px solid ${colors[type] || colors.info} !important;"
         role="alert" data-bs-autohide="true" data-bs-delay="4000">
      <div class="d-flex align-items-center gap-2 p-3">
        <i class="bi bi-${icons[type] || icons.info}" style="color:${colors[type] || colors.info}; font-size:1.1rem;"></i>
        <span style="font-size:0.875rem;">${message}</span>
        <button type="button" class="btn-close btn-close ms-auto" data-bs-dismiss="toast"></button>
      </div>
    </div>`;

  container.insertAdjacentHTML('beforeend', toastHtml);
  const toastEl = document.getElementById(id);
  const toast = new bootstrap.Toast(toastEl);
  toast.show();
  toastEl.addEventListener('hidden.bs.toast', () => toastEl.remove());
}
