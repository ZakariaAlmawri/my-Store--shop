/**
 * Shipment History Archive SPA Client Logic
 * Handles filtering, statistics calculation, and exporting.
 */

let allHistoryData = [];
let visibleData = [];

document.addEventListener('DOMContentLoaded', () => {
    initHistory();
});

async function initHistory() {
    await fetchFilterOptions();
    await fetchHistory();
}

async function fetchFilterOptions() {
    try {
        const cRes = await fetch('/api/shipping-companies');
        const cData = await cRes.json();
        const cSelect = document.getElementById('filterCompany');
        if (cData.companies) {
            cData.companies.forEach(c => cSelect.add(new Option(c.name, c.id)));
        }

        const dRes = await fetch('/api/logistics/drivers/active');
        const dData = await dRes.json();
        const dSelect = document.getElementById('filterDriver');
        if (dData.drivers) {
            dData.drivers.forEach(d => dSelect.add(new Option(d.name, d.id)));
        }
    } catch (e) { console.error('Error fetching filter options', e); }
}

async function fetchHistory() {
    const status = document.getElementById('filterStatus').value;
    const company = document.getElementById('filterCompany').value;
    const driver = document.getElementById('filterDriver').value;

    let url = '/api/shipments/history?';
    if (status) url += `status=${status}&`;
    if (company) url += `company_id=${company}&`;
    if (driver) url += `driver_id=${driver}`;

    document.getElementById('historyList').innerHTML = '<tr><td colspan="8" class="text-center py-5"><div class="spinner-border text-primary"></div></td></tr>';

    try {
        const res = await fetch(url);
        const data = await res.json();
        allHistoryData = data.shipments || [];
        localFilter();
    } catch (e) {
        document.getElementById('historyList').innerHTML = '<tr><td colspan="8" class="text-center text-danger py-4">فشل جلب البيانات</td></tr>';
    }
}

function localFilter() {
    const search = document.getElementById('searchHistory').value.toLowerCase();

    visibleData = allHistoryData.filter(s => {
        return !search ||
            s.tracking_number.toLowerCase().includes(search) ||
            (s.order_id && s.order_id.toString().includes(search)) ||
            s.recipient_name.toLowerCase().includes(search);
    });

    updateStats();
    renderHistoryTable();
}

function updateStats() {
    const total = visibleData.length;
    let delivered = 0, returned = 0, revenue = 0;

    visibleData.forEach(s => {
        if (s.status === 'delivered') delivered++;
        if (s.status === 'returned') returned++;
        revenue += parseFloat(s.shipping_cost || 0);
    });

    const delPct = total > 0 ? Math.round((delivered / total) * 100) : 0;
    const retPct = total > 0 ? Math.round((returned / total) * 100) : 0;

    document.getElementById('stat-total').textContent = total;
    document.getElementById('stat-delivered').textContent = delivered;
    document.getElementById('stat-delivered-pct').textContent = `${delPct}%`;
    document.getElementById('stat-returned').textContent = returned;
    document.getElementById('stat-returned-pct').textContent = `${retPct}%`;
    document.getElementById('stat-revenue').textContent = revenue.toFixed(2);

    document.getElementById('totalCount').textContent = total;
    document.getElementById('visibleCount').textContent = visibleData.length;
}

function renderHistoryTable() {
    const tbody = document.getElementById('historyList');
    tbody.innerHTML = '';

    if (visibleData.length === 0) {
        tbody.innerHTML = '<tr><td colspan="8" class="text-center text-muted py-5"><i class="fa-solid fa-folder-open d-block mb-2 fs-2 opacity-50"></i> لا توجد سجلات مطابقة</td></tr>';
        return;
    }

    visibleData.forEach(s => {
        const bgClass = s.status === 'delivered' ? 'status-delivered' : (s.status === 'returned' ? 'status-returned' : 'status-cancelled');
        const icon = s.status === 'delivered' ? 'fa-check' : (s.status === 'returned' ? 'fa-arrow-rotate-left' : 'fa-xmark');
        const label = s.status === 'delivered' ? 'تم التوصيل' : (s.status === 'returned' ? 'مسترجع' : 'ملغي');
        const completionDate = s.completion_date ? new Date(s.completion_date).toLocaleDateString('ar-SA') : '—';

        tbody.innerHTML += `
            <tr>
                <td>
                    <div class="tracking-badge">${s.tracking_number}</div>
                    ${s.order_id ? `<div class="small mt-1 text-muted">طلب #${s.order_id}</div>` : ''}
                </td>
                <td class="fw-bold">${s.recipient_name}</td>
                <td>${s.company ? s.company.name : '—'}</td>
                <td>${s.zone ? s.zone.name : '—'}</td>
                <td>${s.driver ? s.driver.name : '<span class="text-muted small">غير معين</span>'}</td>
                <td dir="ltr">${completionDate}</td>
                <td><span class="fw-bold text-primary">${s.shipping_cost ? parseFloat(s.shipping_cost).toFixed(2) : '0.00'}</span> ر.س</td>
                <td><span class="status-badge ${bgClass}"><i class="fa-solid ${icon}"></i> ${label}</span></td>
            </tr>
        `;
    });
}

function exportData(format) {
    alert(`بدء تصدير ${visibleData.length} سجل بصيغة ${format.toUpperCase()}...`);
    // Fallback: Window location to trigger download endpoint in real backend.
}
