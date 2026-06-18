/**
 * Logistics Dashboard — KPIs, Charts, Activity Feed
 */

let dailyChart = null;
let companyChart = null;
let currentPeriod = '30d';

document.addEventListener('DOMContentLoaded', () => {
    // Period buttons
    document.getElementById('periodBtns').addEventListener('click', e => {
        const btn = e.target.closest('[data-period]');
        if (!btn) return;
        document.querySelectorAll('#periodBtns .btn').forEach(b => b.classList.remove('active', 'btn-primary'));
        btn.classList.add('active', 'btn-primary');
        currentPeriod = btn.dataset.period;
        loadDashboard();
    });

    loadDashboard();
});

async function loadDashboard() {
    await Promise.all([loadStats(), loadCharts(), loadActivity()]);
}

// ── KPI Stats ────────────────────────────────────────────────

async function loadStats() {
    try {
        const res = await fetch(`/api/logistics/dashboard/stats?period=${currentPeriod}`);
        const data = await res.json();
        document.getElementById('kpiTotal').textContent = data.total_shipments || 0;
        document.getElementById('kpiDelivery').textContent = (data.delivery_rate || 0) + '%';
        document.getElementById('kpiAvgDays').textContent = data.avg_delivery_days || '—';
        document.getElementById('kpiRevenue').textContent = (data.shipping_revenue || 0).toLocaleString('ar-SA') + ' ر.س';
        document.getElementById('kpiReturn').textContent = (data.return_rate || 0) + '%';
        document.getElementById('kpiSatisfaction').textContent = data.customer_satisfaction ? data.customer_satisfaction + '/5' : '—';
    } catch (e) {
        console.error('Stats error:', e);
    }
}

// ── Charts ───────────────────────────────────────────────────

async function loadCharts() {
    try {
        const res = await fetch(`/api/logistics/dashboard/chart-data?period=${currentPeriod}`);
        const data = await res.json();
        renderDailyChart(data.daily || {});
        renderCompanyChart(data.companies || []);
    } catch (e) {
        console.error('Charts error:', e);
    }
}

function renderDailyChart(daily) {
    const labels = Object.keys(daily).sort();
    const delivered = labels.map(d => daily[d]?.delivered || 0);
    const returned = labels.map(d => daily[d]?.returned || 0);
    const pending = labels.map(d => daily[d]?.pending || 0);

    const ctx = document.getElementById('dailyChart').getContext('2d');
    if (dailyChart) dailyChart.destroy();
    dailyChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels,
            datasets: [
                {
                    label: 'تم التوصيل',
                    data: delivered,
                    borderColor: '#22c55e',
                    backgroundColor: 'rgba(34,197,94,.1)',
                    fill: true,
                    tension: .4,
                    pointRadius: 3,
                },
                {
                    label: 'مرتجعة',
                    data: returned,
                    borderColor: '#ef4444',
                    backgroundColor: 'rgba(239,68,68,.1)',
                    fill: true,
                    tension: .4,
                    pointRadius: 3,
                },
                {
                    label: 'قيد المعالجة',
                    data: pending,
                    borderColor: '#f59e0b',
                    backgroundColor: 'rgba(245,158,11,.1)',
                    fill: true,
                    tension: .4,
                    pointRadius: 3,
                },
            ],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { position: 'bottom' } },
            scales: {
                y: { beginAtZero: true, ticks: { precision: 0 } },
                x: { ticks: { maxTicksLimit: 10 } },
            },
        },
    });
}

function renderCompanyChart(companies) {
    const ctx = document.getElementById('companyChart').getContext('2d');
    if (companyChart) companyChart.destroy();

    if (!companies.length) {
        ctx.canvas.parentElement.innerHTML = '<p class="text-muted text-center">لا توجد بيانات</p>';
        return;
    }

    const colors = ['#4f46e5', '#22c55e', '#f59e0b', '#ef4444', '#8b5cf6', '#06b6d4', '#ec4899'];
    companyChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: companies.map(c => c.name),
            datasets: [{
                data: companies.map(c => c.count),
                backgroundColor: colors.slice(0, companies.length),
                borderWidth: 2,
                borderColor: '#fff',
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'bottom', labels: { padding: 12 } },
            },
        },
    });

    // Company performance table
    const tbody = document.getElementById('companyTable');
    const totalShipments = companies.reduce((s, c) => s + c.count, 0);
    tbody.innerHTML = companies.map((c, i) => {
        const pct = totalShipments ? Math.round(c.count / totalShipments * 100) : 0;
        const scoreColor = pct > 40 ? 'success' : pct > 20 ? 'warning' : 'secondary';
        return `
            <tr>
                <td>
                    <span class="d-inline-block rounded-circle me-2" style="width:10px;height:10px;background:${colors[i] || '#ccc'}"></span>
                    ${c.name}
                </td>
                <td>${c.count}</td>
                <td><span class="badge bg-${scoreColor}">${pct}%</span></td>
            </tr>
        `;
    }).join('');
}

// ── Activity Feed ────────────────────────────────────────────

async function loadActivity() {
    try {
        const res = await fetch('/api/logistics/dashboard/activity');
        const data = await res.json();
        const feed = document.getElementById('activityFeed');

        if (!data.activities || data.activities.length === 0) {
            feed.innerHTML = '<div class="text-center text-muted py-4">لا يوجد تحديثات</div>';
            return;
        }

        feed.innerHTML = data.activities.map(a => {
            const timeAgo = getTimeAgo(a.created_at);
            return `
                <div class="activity-item">
                    <span class="activity-icon">${a.icon || '📦'}</span>
                    <div class="activity-content">
                        <span class="tracking">[${a.tracking_number}]</span>
                        <span class="status-label me-1">→ ${a.status_label}</span>
                        ${a.note ? `<div class="small text-muted">${a.note}</div>` : ''}
                        <div class="time">${timeAgo}</div>
                    </div>
                </div>
            `;
        }).join('');
    } catch (e) {
        console.error('Activity error:', e);
    }
}

function getTimeAgo(iso) {
    if (!iso) return '';
    const diff = (Date.now() - new Date(iso).getTime()) / 1000;
    if (diff < 60) return 'منذ أقل من دقيقة';
    if (diff < 3600) return `منذ ${Math.floor(diff / 60)} دقيقة`;
    if (diff < 86400) return `منذ ${Math.floor(diff / 3600)} ساعة`;
    return `منذ ${Math.floor(diff / 86400)} يوم`;
}
