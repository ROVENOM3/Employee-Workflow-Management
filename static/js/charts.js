/**
 * charts.js — Dashboard Chart Loaders
 * Fetches data from backend API and renders Chart.js charts.
 */

// ── Chart.js Global Defaults ──────────────────────────────────────
Chart.defaults.color = '#7c8db5';
Chart.defaults.font.family = 'Inter, sans-serif';
Chart.defaults.font.size = 12;

// ── Gradient helper ───────────────────────────────────────────────
function makeGradient(ctx, colors) {
  const gradient = ctx.createLinearGradient(0, 0, 0, 300);
  gradient.addColorStop(0, colors[0]);
  gradient.addColorStop(1, colors[1]);
  return gradient;
}

// ── Status Pie Chart ─────────────────────────────────────────────
async function loadStatusPieChart() {
  try {
    const res = await fetch('/api/dashboard/tasks-by-status');
    const d = await res.json();
    const ctx = document.getElementById('statusPieChart');
    if (!ctx) return;

    new Chart(ctx, {
      type: 'doughnut',
      data: {
        labels: d.labels,
        datasets: [{
          data: d.data,
          backgroundColor: d.colors,
          borderWidth: 2,
          borderColor: '#1a1d2e',
          hoverBorderWidth: 0,
          hoverOffset: 8,
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: '68%',
        plugins: {
          legend: {
            position: 'bottom',
            labels: {
              padding: 16,
              usePointStyle: true,
              pointStyleWidth: 8,
              font: { size: 11, weight: '600' },
            }
          },
          tooltip: {
            callbacks: {
              label: (ctx) => {
                const total = ctx.dataset.data.reduce((a, b) => a + b, 0);
                const pct = total > 0 ? ((ctx.parsed / total) * 100).toFixed(1) : 0;
                return ` ${ctx.label}: ${ctx.parsed} (${pct}%)`;
              }
            }
          }
        }
      }
    });
  } catch (e) {
    console.warn('Status pie chart failed:', e);
  }
}

// ── Department Bar Chart ──────────────────────────────────────────
async function loadDeptBarChart() {
  try {
    const res = await fetch('/api/dashboard/dept-tasks');
    const d = await res.json();
    const ctx = document.getElementById('deptBarChart');
    if (!ctx) return;

    const gradient = makeGradient(ctx.getContext('2d'),
      ['rgba(99,102,241,0.8)', 'rgba(99,102,241,0.2)']);

    new Chart(ctx, {
      type: 'bar',
      data: {
        labels: d.labels,
        datasets: [{
          label: 'Total Tasks',
          data: d.data,
          backgroundColor: gradient,
          borderColor: '#6366f1',
          borderWidth: 1.5,
          borderRadius: 6,
          borderSkipped: false,
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
        },
        scales: {
          y: {
            beginAtZero: true,
            grid: { color: 'rgba(255,255,255,0.05)' },
          },
          x: {
            grid: { display: false },
          }
        }
      }
    });
  } catch (e) {
    console.warn('Dept bar chart failed:', e);
  }
}

// ── Monthly Line Chart ────────────────────────────────────────────
async function loadMonthlyLineChart() {
  try {
    const res = await fetch('/api/dashboard/monthly-trend');
    const d = await res.json();
    const ctx = document.getElementById('monthlyLineChart');
    if (!ctx) return;

    const gradGreen = makeGradient(ctx.getContext('2d'),
      ['rgba(16,185,129,0.35)', 'rgba(16,185,129,0.0)']);
    const gradBlue = makeGradient(ctx.getContext('2d'),
      ['rgba(99,102,241,0.25)', 'rgba(99,102,241,0.0)']);

    new Chart(ctx, {
      type: 'line',
      data: {
        labels: d.labels,
        datasets: [
          {
            label: 'Total Assigned',
            data: d.totalData || [],
            borderColor: '#6366f1',
            backgroundColor: gradBlue,
            borderWidth: 2,
            tension: 0.4,
            fill: true,
            pointBackgroundColor: '#6366f1',
            pointBorderColor: '#1a1d2e',
            pointBorderWidth: 2,
            pointRadius: 4,
            pointHoverRadius: 7,
          },
          {
            label: 'Completed',
            data: d.data,
            borderColor: '#10b981',
            backgroundColor: gradGreen,
            borderWidth: 2.5,
            tension: 0.4,
            fill: true,
            pointBackgroundColor: '#10b981',
            pointBorderColor: '#1a1d2e',
            pointBorderWidth: 2,
            pointRadius: 4,
            pointHoverRadius: 7,
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: {
            display: true,
            position: 'top',
            labels: {
              usePointStyle: true,
              pointStyleWidth: 8,
              font: { size: 11, weight: '600' },
            }
          },
          tooltip: {
            backgroundColor: '#1a1d2e',
            titleColor: '#e2e8f0',
            bodyColor: '#7c8db5',
            borderColor: 'rgba(255,255,255,0.08)',
            borderWidth: 1,
          }
        },
        scales: {
          y: {
            beginAtZero: true,
            grid: { color: 'rgba(255,255,255,0.05)' },
          },
          x: {
            grid: { display: false },
          }
        }
      }
    });
  } catch (e) {
    console.warn('Monthly line chart failed:', e);
  }
}
