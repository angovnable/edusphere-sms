/* School Management System — Main JavaScript */

// ── ALERTS ─────────────────────────────────────────────────────────────────
document.querySelectorAll('.alert').forEach(a => {
  const close = document.createElement('button');
  close.innerHTML = '✕';
  close.style.cssText = 'margin-left:auto;background:none;border:none;cursor:pointer;opacity:.6;font-size:14px;padding:0 4px;';
  close.onclick = () => a.remove();
  a.appendChild(close);
  setTimeout(() => { if(a.parentNode) a.style.opacity='0', setTimeout(()=>a.remove(),300); }, 5000);
});

// ── MODALS ─────────────────────────────────────────────────────────────────
function openModal(id) {
  const m = document.getElementById(id);
  if (m) m.classList.add('active');
}
function closeModal(id) {
  const m = document.getElementById(id);
  if (m) m.classList.remove('active');
}
document.querySelectorAll('.modal-overlay').forEach(overlay => {
  overlay.addEventListener('click', e => {
    if (e.target === overlay) overlay.classList.remove('active');
  });
});
document.querySelectorAll('[data-modal]').forEach(btn => {
  btn.addEventListener('click', () => openModal(btn.dataset.modal));
});
document.querySelectorAll('[data-close-modal]').forEach(btn => {
  btn.addEventListener('click', () => closeModal(btn.dataset.closeModal));
});

// ── TABS ────────────────────────────────────────────────────────────────────
document.querySelectorAll('.tabs').forEach(tabGroup => {
  tabGroup.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      tabGroup.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const target = btn.dataset.tab;
      document.querySelectorAll('.tab-panel').forEach(p => {
        p.classList.toggle('active', p.id === target);
      });
    });
  });
});

// ── CONFIRM DELETE ──────────────────────────────────────────────────────────
document.querySelectorAll('[data-confirm]').forEach(btn => {
  btn.addEventListener('click', e => {
    if (!confirm(btn.dataset.confirm || 'Are you sure?')) {
      e.preventDefault();
      return false;
    }
  });
});

// ── SEARCH FILTER ────────────────────────────────────────────────────────────
function initTableSearch(inputId, tableId) {
  const input = document.getElementById(inputId);
  const table = document.getElementById(tableId);
  if (!input || !table) return;
  input.addEventListener('input', () => {
    const q = input.value.toLowerCase();
    table.querySelectorAll('tbody tr').forEach(row => {
      row.style.display = row.textContent.toLowerCase().includes(q) ? '' : 'none';
    });
  });
}

// ── NOTIFICATIONS ────────────────────────────────────────────────────────────
function showToast(msg, type = 'success') {
  const toast = document.createElement('div');
  const icons = { success: '✓', error: '✕', warning: '⚠', info: 'ℹ' };
  const colors = { success: '#10b981', error: '#ef4444', warning: '#f59e0b', info: '#3d7fd4' };
  toast.style.cssText = `
    position:fixed;bottom:24px;right:24px;z-index:9999;
    background:white;border-radius:12px;padding:14px 18px;
    box-shadow:0 10px 40px rgba(0,0,0,.15);border-left:4px solid ${colors[type]};
    display:flex;align-items:center;gap:10px;max-width:360px;
    font-family:'DM Sans',sans-serif;font-size:.875rem;color:#334155;
    animation:slideIn .3s ease;
  `;
  toast.innerHTML = `<span style="font-size:16px;color:${colors[type]}">${icons[type]}</span><span>${msg}</span>`;
  document.body.appendChild(toast);
  setTimeout(() => { toast.style.opacity='0'; toast.style.transform='translateX(20px)'; toast.style.transition='.3s'; setTimeout(()=>toast.remove(),300); }, 3500);
}

const style = document.createElement('style');
style.textContent = `@keyframes slideIn{from{opacity:0;transform:translateX(20px)}to{opacity:1;transform:translateX(0)}}`;
document.head.appendChild(style);

// ── FORM VALIDATION ──────────────────────────────────────────────────────────
document.querySelectorAll('form[data-validate]').forEach(form => {
  form.addEventListener('submit', e => {
    let valid = true;
    form.querySelectorAll('[required]').forEach(field => {
      field.style.borderColor = '';
      if (!field.value.trim()) {
        field.style.borderColor = '#ef4444';
        valid = false;
      }
    });
    if (!valid) {
      e.preventDefault();
      showToast('Please fill in all required fields.', 'warning');
    }
  });
});

// ── SIDEBAR MOBILE TOGGLE ─────────────────────────────────────────────────────
const mobileToggle = document.getElementById('mobile-toggle');
const sidebar = document.querySelector('.sidebar');
if (mobileToggle && sidebar) {
  mobileToggle.addEventListener('click', () => sidebar.classList.toggle('open'));
}

// ── CHARTS (Chart.js integration) ────────────────────────────────────────────
function createBarChart(canvasId, labels, datasets, options = {}) {
  const ctx = document.getElementById(canvasId);
  if (!ctx || typeof Chart === 'undefined') return;
  return new Chart(ctx, {
    type: 'bar',
    data: { labels, datasets },
    options: {
      responsive: true,
      maintainAspectRatio: true,
      plugins: { legend: { display: datasets.length > 1 }, tooltip: { mode: 'index' } },
      scales: {
        y: { beginAtZero: true, grid: { color: 'rgba(0,0,0,.04)' }, ticks: { font: { family: 'DM Sans' } } },
        x: { grid: { display: false }, ticks: { font: { family: 'DM Sans' } } }
      },
      ...options
    }
  });
}

function createLineChart(canvasId, labels, datasets, options = {}) {
  const ctx = document.getElementById(canvasId);
  if (!ctx || typeof Chart === 'undefined') return;
  return new Chart(ctx, {
    type: 'line',
    data: { labels, datasets },
    options: {
      responsive: true,
      plugins: { legend: { display: true } },
      scales: {
        y: { beginAtZero: false, grid: { color: 'rgba(0,0,0,.04)' } },
        x: { grid: { display: false } }
      },
      ...options
    }
  });
}

function createDoughnutChart(canvasId, labels, data, colors) {
  const ctx = document.getElementById(canvasId);
  if (!ctx || typeof Chart === 'undefined') return;
  return new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels,
      datasets: [{ data, backgroundColor: colors, borderWidth: 0 }]
    },
    options: {
      responsive: true,
      cutout: '70%',
      plugins: { legend: { position: 'bottom', labels: { padding: 16, font: { family: 'DM Sans', size: 12 } } } }
    }
  });
}

// ── PRINT ─────────────────────────────────────────────────────────────────────
function printSection(id) {
  const el = document.getElementById(id);
  if (!el) return;
  const win = window.open('', '_blank');
  win.document.write(`
    <html><head><title>Print</title>
    <link rel="stylesheet" href="/static/css/main.css">
    <style>body{padding:20px}@media print{.no-print{display:none}}</style>
    </head><body>${el.outerHTML}</body></html>
  `);
  win.document.close();
  win.focus();
  setTimeout(() => win.print(), 500);
}

// M-Pesa STK Push simulation
function initiateMpesa(studentId, amount, phone) {
  if (!phone || phone.length < 10) {
    showToast('Please enter a valid phone number.', 'warning');
    return;
  }
  showToast(`STK Push sent to ${phone}. Enter PIN on your phone.`, 'info');
  // In production: POST to /fees/mpesa/stkpush
}

// ── DATA EXPORT ───────────────────────────────────────────────────────────────
function exportTableCSV(tableId, filename) {
  const table = document.getElementById(tableId);
  if (!table) return;
  const rows = [...table.querySelectorAll('tr')].map(r =>
    [...r.querySelectorAll('th,td')].map(c => `"${c.textContent.trim().replace(/"/g,'""')}"`).join(',')
  );
  const blob = new Blob([rows.join('\n')], { type: 'text/csv' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = filename || 'export.csv';
  a.click();
}

// Auto-init search
document.querySelectorAll('[data-search-table]').forEach(input => {
  initTableSearch(input.id, input.dataset.searchTable);
});
