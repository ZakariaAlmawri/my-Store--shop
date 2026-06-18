/**
 * Shipping Calculator Simulator — Admin Tool
 */

document.addEventListener('DOMContentLoaded', () => {
    loadZones();
    document.getElementById('calcForm').addEventListener('submit', runCalculation);
});

async function loadZones() {
    try {
        const res = await fetch('/api/shipping-zones');
        const data = await res.json();
        const sel = document.getElementById('zoneSelect');
        (data.zones || []).forEach(z => {
            sel.add(new Option(z.name_ar || z.name || `Zone #${z.id}`, z.id));
        });
    } catch (e) {
        console.error('Error loading zones:', e);
    }
}

async function runCalculation(e) {
    e.preventDefault();

    const zoneId = parseInt(document.getElementById('zoneSelect').value);
    if (!zoneId) { alert('اختر المنطقة'); return; }

    // Show loading
    document.getElementById('loadingState').classList.remove('d-none');
    document.getElementById('emptyState').classList.add('d-none');
    document.getElementById('resultsContainer').classList.add('d-none');
    document.getElementById('errorState').classList.add('d-none');

    const cats = document.getElementById('categoriesInput').value
        .split(',').map(c => c.trim()).filter(Boolean);

    const payload = {
        zone_id: zoneId,
        total_weight: parseFloat(document.getElementById('weightInput').value) || 1.0,
        order_amount: parseFloat(document.getElementById('amountInput').value) || 0,
        product_categories: cats,
        customer_group: document.getElementById('customerGroup').value || null,
        coupon_code: document.getElementById('couponInput').value || null,
    };

    try {
        const res = await fetch('/api/shipping/calculate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
        });
        const data = await res.json();
        document.getElementById('loadingState').classList.add('d-none');

        if (!data.success) {
            document.getElementById('errorState').classList.remove('d-none');
            document.getElementById('errorMessage').textContent = data.message || 'لا توجد خيارات متاحة';
            return;
        }

        renderResults(data);

    } catch (err) {
        document.getElementById('loadingState').classList.add('d-none');
        document.getElementById('errorState').classList.remove('d-none');
        document.getElementById('errorMessage').textContent = 'خطأ في الاتصال بالخادم';
        console.error(err);
    }
}

function renderResults(data) {
    document.getElementById('resultsContainer').classList.remove('d-none');

    // Summary
    const available = data.options.filter(o => o.available);
    const unavailable = data.options.filter(o => !o.available);
    document.getElementById('resultSummary').innerHTML = `
        <i class="fa-solid fa-chart-simple me-2"></i>
        <strong>${available.length}</strong> خيار شحن متاح
        ${unavailable.length ? `<span class="text-muted ms-2">(${unavailable.length} غير متاح)</span>` : ''}
        — المنطقة: <strong>${data.zone?.name || ''}</strong>
    `;

    // Options
    const list = document.getElementById('optionsList');
    list.innerHTML = '';

    data.options.forEach(opt => {
        const badges = [];
        if (opt.is_free) badges.push('<span class="badge bg-success me-1">مجاني</span>');
        if (opt.is_cheapest) badges.push('<span class="badge bg-info me-1">الأرخص</span>');
        if (opt.is_fastest) badges.push('<span class="badge bg-warning text-dark me-1">الأسرع</span>');
        if (opt.is_recommended) badges.push('<span class="badge bg-primary me-1">⭐ موصى به</span>');

        const priceHtml = opt.is_free
            ? `<span class="text-success fw-bold fs-5">مجاني</span>
               <small class="text-decoration-line-through text-muted ms-1">${opt.original_price} ر.س</small>`
            : `<span class="fw-bold fs-5">${opt.price} ر.س</span>`;

        // Breakdown steps
        let breakdownHtml = '';
        if (opt.breakdown && opt.breakdown.length > 0) {
            breakdownHtml = `
                <div class="mt-3 border-top pt-2">
                    <small class="fw-semibold text-muted d-block mb-1"><i class="fa-solid fa-list-check me-1"></i>تفاصيل الحساب:</small>
                    ${opt.breakdown.map(b => `
                        <div class="d-flex justify-content-between small">
                            <span>${b.step}</span>
                            <span class="${b.value < 0 ? 'text-success' : ''}">${b.value >= 0 ? '+' : ''}${b.value.toFixed(2)} ر.س</span>
                        </div>
                    `).join('')}
                </div>
            `;
        }

        const cardClass = !opt.available ? 'opacity-50' : (opt.is_recommended ? 'border-primary' : '');

        list.innerHTML += `
            <div class="card mb-3 border shadow-sm ${cardClass}">
                <div class="card-body">
                    <div class="d-flex justify-content-between align-items-start">
                        <div>
                            <h6 class="mb-1">
                                ${opt.company_logo ? `<img src="${opt.company_logo}" style="height:20px;width:auto;border-radius:4px;" class="me-1">` : ''}
                                ${opt.company_name} — ${opt.method_name}
                            </h6>
                            <div class="mb-1">${badges.join('')}</div>
                            <small class="text-muted"><i class="fa-regular fa-clock me-1"></i>${opt.estimated_days}</small>
                            ${!opt.available ? `<div class="text-danger small mt-1"><i class="fa-solid fa-ban me-1"></i>${opt.unavailable_reason}</div>` : ''}
                            ${opt.is_free && opt.free_rule_name ? `<div class="text-success small mt-1"><i class="fa-solid fa-gift me-1"></i>${opt.free_rule_name}</div>` : ''}
                        </div>
                        <div class="text-end">${priceHtml}</div>
                    </div>
                    ${breakdownHtml}
                </div>
            </div>
        `;
    });
}
