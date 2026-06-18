/**
 * Active Shipments SPA Client Logic
 * Handles real-time polling, KPIs, filtering, drawer, and bulk actions.
 */

let shipmentsData = [];
let driversData = [];
let pollingInterval = null;

document.addEventListener('DOMContentLoaded', () => {
    initActiveShipments();
});

async function initActiveShipments() {
    await fetchActiveShipments();
    await fetchFiltersData();

    // Start polling every 60s
    pollingInterval = setInterval(fetchActiveShipments, 60000);
}

// ── DATA FETCHING ────────────────────────────────────────────────────────────

async function fetchActiveShipments() {
    try {
        const res = await fetch('/api/shipments/active');
        const data = await res.json();
        shipmentsData = data.shipments || [];
        updateKPIs();
        filterTable();
    } catch (e) {
        console.error("Error fetching active shipments", e);
    }
}

async function fetchFiltersData() {
    try {
        // Fetch companies for filter
        const cRes = await fetch('/api/shipping-companies?status=active');
        const cData = await cRes.json();
        const cSelect = document.getElementById('filterCompany');
        if (cData.companies) {
            cData.companies.forEach(c => {
                cSelect.add(new Option(c.name, c.id));
            });
        }

        // Fetch drivers for bulk assign modal
        const dRes = await fetch('/api/logistics/drivers/active'); // Reusing existing drivers endpoint if exists
        const dData = await dRes.json();
        const dSelect = document.getElementById('driverSelect');
        driversData = dData.drivers || [];
        driversData.forEach(d => {
            dSelect.add(new Option(`${d.name} (${d.phone})`, d.id));
        });
    } catch (e) {
        console.error("Error fetching filters", e);
    }
}

// ── KPIs & TABLE RENDERING ───────────────────────────────────────────────────

function updateKPIs() {
    const counts = { total: 0, warehouse: 0, out: 0, delayed: 0, failed: 0 };

    shipmentsData.forEach(s => {
        counts.total++;
        if (s.status === 'in_warehouse') counts.warehouse++;
        if (s.status === 'out_for_delivery') counts.out++;
        if (s.status === 'delayed') counts.delayed++;
        if (s.status === 'delivery_attempt') counts.failed++;
    });

    document.getElementById('kpi-total').textContent = counts.total;
    document.getElementById('kpi-warehouse').textContent = counts.warehouse;
    document.getElementById('kpi-out').textContent = counts.out;
    document.getElementById('kpi-delayed').textContent = counts.delayed;
    document.getElementById('kpi-failed').textContent = counts.failed;
}

function filterTable() {
    const search = document.getElementById('searchShipment')?.value.toLowerCase() || '';
    const status = document.getElementById('filterStatus')?.value || '';
    const company = document.getElementById('filterCompany')?.options[document.getElementById('filterCompany')?.selectedIndex]?.text || '';

    const filtered = shipmentsData.filter(s => {
        const matchSearch = !search ||
            s.tracking_number.toLowerCase().includes(search) ||
            (s.order_id && s.order_id.toString().includes(search)) ||
            s.recipient_name.toLowerCase().includes(search) ||
            s.recipient_phone.includes(search);

        const matchStatus = !status || s.status === status;
        const matchCompany = !document.getElementById('filterCompany')?.value || (s.company && s.company.name === company);

        return matchSearch && matchStatus && matchCompany;
    });

    renderTable(filtered);
}

function renderTable(shipments) {
    const tbody = document.getElementById('shipmentsList');
    tbody.innerHTML = '';

    if (shipments.length === 0) {
        tbody.innerHTML = `<tr><td colspan="9" class="text-center py-5 text-muted">لا توجد شحنات تطابق معايير البحث</td></tr>`;
        return;
    }

    shipments.forEach(s => {
        const statusMap = {
            'pending': { text: 'قيد الانتظار', icon: 'fa-hourglass-half', class: 'status-pending' },
            'picked_up': { text: 'تم الاستلام', icon: 'fa-box', class: 'status-picked_up' },
            'in_warehouse': { text: 'في المستودع', icon: 'fa-warehouse', class: 'status-in_warehouse' },
            'out_for_delivery': { text: 'خرج للتوصيل', icon: 'fa-truck', class: 'status-out_for_delivery' },
            'delivery_attempt': { text: 'محاولة فاشلة', icon: 'fa-triangle-exclamation', class: 'status-delivery_attempt' },
            'delayed': { text: 'متأخر', icon: 'fa-clock', class: 'status-delayed' }
        };
        const st = statusMap[s.status] || { text: s.status, icon: 'fa-box', class: 'status-pending' };

        const row = document.createElement('tr');
        if (s.status === 'delayed') row.classList.add('row-delayed');

        const updatedAt = s.updated_at ? new Date(s.updated_at).toLocaleString('ar-SA') : '—';
        const driverName = s.driver ? `<span class="badge bg-secondary rounded-pill fw-normal px-2"><i class="fa-solid fa-user me-1"></i>${s.driver.name}</span>` : '<span class="text-muted small">غير معين</span>';
        const companyName = s.company ? `<div>${s.company.logo_url ? `<img src="${s.company.logo_url}" width="20" class="me-1">` : ''}${s.company.name}</div><div class="small text-muted">${s.method ? s.method.name : ''}</div>` : '—';

        row.innerHTML = `
            <td><input type="checkbox" class="form-check-input row-checkbox" value="${s.id}" onchange="updateBulkActions()"></td>
            <td>
                <div class="tracking-badge" onclick="openDrawer(${s.id}, '${s.tracking_number}')">${s.tracking_number}</div>
                ${s.order_id ? `<a href="/admin/orders/${s.order_id}" class="small text-decoration-none d-block mt-1">#${s.order_id}</a>` : ''}
            </td>
            <td>
                <div class="fw-bold">${s.recipient_name}</div>
                <div class="small text-muted" dir="ltr"><i class="fa-solid fa-phone ms-1"></i>${s.recipient_phone}</div>
            </td>
            <td>${companyName}</td>
            <td>${s.zone ? s.zone.name : '—'}</td>
            <td>${driverName}</td>
            <td><div class="status-badge ${st.class}"><i class="fa-solid ${st.icon}"></i> ${st.text}</div></td>
            <td class="small" dir="ltr">${updatedAt}</td>
            <td>
                <button class="btn btn-sm btn-light rounded-circle" onclick="openDrawer(${s.id}, '${s.tracking_number}')" title="التفاصيل والتتبع"><i class="fa-solid fa-magnifying-glass"></i></button>
            </td>
        `;
        tbody.appendChild(row);
    });

    // Reset bulk actions state
    document.getElementById('selectAll').checked = false;
    updateBulkActions();
}

// ── BULK ACTIONS ─────────────────────────────────────────────────────────────

function toggleSelectAll() {
    const isChecked = document.getElementById('selectAll').checked;
    document.querySelectorAll('.row-checkbox').forEach(cb => cb.checked = isChecked);
    updateBulkActions();
}

function updateBulkActions() {
    const selectedCount = document.querySelectorAll('.row-checkbox:checked').length;
    document.getElementById('selectedCount').textContent = selectedCount;
    document.getElementById('assignCount').textContent = selectedCount;

    const disabled = selectedCount === 0;
    document.getElementById('btnBulkAssign').disabled = disabled;
    document.getElementById('btnBulkPrint').disabled = disabled;
}

async function confirmBulkAssign() {
    const selectedCheckboxes = document.querySelectorAll('.row-checkbox:checked');
    const ids = Array.from(selectedCheckboxes).map(cb => parseInt(cb.value));
    const driverId = document.getElementById('driverSelect').value;

    if (!driverId) {
        alert("الرجاء اختيار سائق");
        return;
    }

    try {
        const res = await fetch('/api/shipments/bulk-assign-driver', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ shipment_ids: ids, driver_id: parseInt(driverId) })
        });
        const data = await res.json();
        if (data.success) {
            // Close modal
            const noJQ = document.getElementById('assignDriverModal');
            const modal = bootstrap.Modal.getInstance(noJQ);
            if (modal) modal.hide();

            // Refresh
            await fetchActiveShipments();
            alert(`تم تعيين السائق بنجاح لـ ${data.updated_count} شحنة`);
        } else {
            alert(data.error || "حدث خطأ أثناء التعيين");
        }
    } catch (e) {
        alert("خطأ في الاتصال");
    }
}

function exportExcel() {
    window.location.href = '/api/shipments/export?type=active';
}

// ── DRAWER (DETAILS & TIMELINE) ──────────────────────────────────────────────

async function openDrawer(id, tracking_number) {
    const overlay = document.getElementById('drawerOverlay');
    const drawer = document.getElementById('shipmentDrawer');
    const body = document.getElementById('drawerBody');
    const title = document.getElementById('drawerTitle');
    const subtitle = document.getElementById('drawerSubtitle');

    title.textContent = `رقم التتبع: ${tracking_number}`;
    subtitle.innerHTML = 'جاري التحميل <i class="fa-solid fa-circle-notch fa-spin ms-1"></i>';
    body.innerHTML = `<div class="text-center py-5"><div class="spinner-border text-primary"></div></div>`;

    overlay.classList.add('active');
    setTimeout(() => drawer.classList.add('active'), 10);

    try {
        const res = await fetch(`/api/shipments/${id}`);
        const data = await res.json();

        if (data.success) {
            renderDrawerContent(data.shipment);
            subtitle.innerHTML = `<span class="text-success"><i class="fa-solid fa-check"></i> تم التحديث للتو</span>`;
        } else {
            body.innerHTML = `<div class="alert alert-danger">فشل تحميل التفاصيل: ${data.detail || ''}</div>`;
            subtitle.textContent = '';
        }
    } catch (e) {
        body.innerHTML = `<div class="alert alert-danger">خطأ في الاتصال بالخادم</div>`;
        subtitle.textContent = '';
    }
}

function closeDrawer() {
    document.getElementById('shipmentDrawer').classList.remove('active');
    setTimeout(() => document.getElementById('drawerOverlay').classList.remove('active'), 300);
}

function renderDrawerContent(shipment) {
    const body = document.getElementById('drawerBody');

    // Status color mappings
    const isCompleted = ['delivered', 'returned', 'cancelled'].includes(shipment.status);

    let timelineHTML = `<div class="tracking-timeline mb-4">`;
    if (shipment.history && shipment.history.length > 0) {
        shipment.history.forEach((h, i) => {
            const isLatest = i === 0;
            const dateStr = h.date ? new Date(h.date).toLocaleString('ar-SA') : '';
            timelineHTML += `
                <div class="timeline-item ${isLatest ? 'current' : 'completed'}">
                    <div class="timeline-date" dir="ltr">${dateStr}</div>
                    <div class="timeline-title">${h.status}</div>
                    ${h.note ? `<div class="timeline-note">${h.note}</div>` : ''}
                </div>
            `;
        });
    } else {
        timelineHTML += `<div class="text-muted"><i class="fa-solid fa-info-circle ms-1"></i> لا يوجد سجل تتبع متاح حتى الآن</div>`;
    }
    timelineHTML += `</div>`;

    // Info sections
    const html = `
        <!-- Timeline Section -->
        <h6 class="fw-bold mb-3"><i class="fa-solid fa-route text-muted me-2"></i> سجل التتبع</h6>
        ${timelineHTML}
        
        <!-- Customer Info -->
        <div class="info-section">
            <h6><i class="fa-solid fa-user"></i> بينات العميل</h6>
            <div class="info-row"><span class="info-label">الاسم</span><span class="info-value">${shipment.recipient.name}</span></div>
            <div class="info-row"><span class="info-label">الهاتف</span><span class="info-value" dir="ltr">${shipment.recipient.phone}</span></div>
            <div class="info-row border-bottom-0 pb-0">
                <span class="info-label">العنوان</span>
                <span class="info-value text-end">
                    ${shipment.zone ? shipment.zone.name + '<br>' : ''}
                    ${shipment.recipient.address.address_line_1 || '—'}
                </span>
            </div>
            <div class="mt-2 d-flex gap-2">
                <a href="tel:${shipment.recipient.phone}" class="btn btn-sm btn-outline-secondary rounded-pill flex-fill"><i class="fa-solid fa-phone me-1"></i> اتصال</a>
                <a href="https://wa.me/${shipment.recipient.phone.replace('+', '')}" target="_blank" class="btn btn-sm btn-outline-success rounded-pill flex-fill"><i class="fa-brands fa-whatsapp me-1"></i> واتساب</a>
            </div>
        </div>
        
        <!-- Package Info -->
        <div class="info-section">
            <h6><i class="fa-solid fa-box"></i> معلومات الشحنة</h6>
            <div class="info-row"><span class="info-label">الشركة الناقلة</span><span class="info-value">${shipment.company ? shipment.company.name : '—'}</span></div>
            <div class="info-row"><span class="info-label">الوزن</span><span class="info-value">${shipment.package.weight || 0} كجم</span></div>
            ${shipment.cod.is_cod ? `<div class="info-row"><span class="info-label">مبلغ الدفع عند الاستلام</span><span class="info-value text-danger fw-bold">${shipment.cod.amount} ر.س</span></div>` : ''}
            <div class="info-row border-bottom-0 pb-0"><span class="info-label">تاريخ التوصيل المتوقع</span><span class="info-value">${shipment.estimated_delivery ? new Date(shipment.estimated_delivery).toLocaleDateString('ar-SA') : '—'}</span></div>
        </div>
        
        <!-- Driver Info (if assigned) -->
        ${shipment.driver ? `
        <div class="info-section mb-0">
            <h6><i class="fa-solid fa-steering-wheel"></i> السائق المعين</h6>
            <div class="info-row"><span class="info-label">السائق</span><span class="info-value">${shipment.driver.name}</span></div>
            <div class="info-row border-bottom-0 pb-0"><span class="info-label">رقم التواصل</span><span class="info-value" dir="ltr">${shipment.driver.phone || '—'}</span></div>
        </div>
        ` : `
        <div class="info-section mb-0 border border-warning border-opacity-50" style="background:#fffbeb">
            <h6 class="text-warning mb-1"><i class="fa-solid fa-triangle-exclamation"></i> لم يتم تعيين سائق بعد</h6>
            <p class="small text-muted mb-0">قم بتعيين سائق أو تحديث الحالة إلى "جاهز للتسليم" المباشر.</p>
        </div>`}
    `;

    body.innerHTML = html;
}
