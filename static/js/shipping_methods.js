/**
 * Shipping Methods — Full SPA client logic
 * Card-based layout, 2-phase modal, CRUD, filtering, templates
 */
document.addEventListener('DOMContentLoaded', () => smInit());

let smAllMethods = [];
let smCompanies = [];
let smZones = [];
let smCurrentFilter = 'all';
let smDeleteId = null;
let smCurrentPhase = 1;

async function smInit() {
    await Promise.all([smLoadMethods(), smLoadCompanies(), smLoadZones()]);

    document.querySelectorAll('.sm-pill').forEach(pill => {
        pill.addEventListener('click', function () {
            document.querySelectorAll('.sm-pill').forEach(p => p.classList.remove('active'));
            this.classList.add('active');
            smCurrentFilter = this.dataset.filter;
            smRender();
        });
    });

    let debounce;
    document.getElementById('sm-search').addEventListener('input', () => {
        clearTimeout(debounce);
        debounce = setTimeout(smRender, 300);
    });

    // Toggle pricing when "free" is checked
    document.getElementById('sm-free').addEventListener('change', function () {
        document.getElementById('sm-pricing-row').style.display = this.checked ? 'none' : 'flex';
    });
}

async function smLoadMethods() {
    try {
        const res = await fetch('/api/shipping-methods');
        const data = await res.json();
        smAllMethods = data.methods || [];
        smRender();
    } catch (e) { console.error('Error loading methods:', e); }
}

async function smLoadCompanies() {
    try {
        const res = await fetch('/api/shipping-companies?status=active&per_page=100');
        const data = await res.json();
        smCompanies = data.companies || [];
    } catch (e) { console.error(e); }
}

async function smLoadZones() {
    try {
        const res = await fetch('/api/shipping-zones?status=active');
        const data = await res.json();
        smZones = data.zones || [];
    } catch (e) { console.error(e); }
}

function smRender() {
    const skeleton = document.getElementById('sm-skeleton');
    const grid = document.getElementById('sm-grid');
    const empty = document.getElementById('sm-empty');
    const search = document.getElementById('sm-search').value.trim().toLowerCase();

    skeleton.style.display = 'none';

    let filtered = smAllMethods;
    if (smCurrentFilter === 'active') filtered = filtered.filter(m => m.status);
    else if (['standard', 'express', 'same_day', 'next_day', 'scheduled', 'pickup'].includes(smCurrentFilter))
        filtered = filtered.filter(m => m.shipping_type === smCurrentFilter);

    if (search) {
        filtered = filtered.filter(m =>
            (m.name_ar || '').toLowerCase().includes(search) ||
            (m.name_en || '').toLowerCase().includes(search)
        );
    }

    if (filtered.length === 0 && smAllMethods.length === 0) {
        grid.style.display = 'none';
        empty.style.display = 'block';
        return;
    }
    if (filtered.length === 0) {
        grid.style.display = 'none';
        empty.style.display = 'block';
        return;
    }

    empty.style.display = 'none';
    grid.style.display = 'grid';

    const typeLabels = {
        standard: 'عادي', express: 'سريع', same_day: 'نفس اليوم',
        next_day: 'اليوم التالي', scheduled: 'مجدول', pickup: 'استلام'
    };

    grid.innerHTML = filtered.map(m => {
        const deliveryText = m.days_min === 0 && m.days_max === 0 ? 'فوري'
            : m.days_min === m.days_max ? `${m.days_min} أيام` : `${m.days_min}-${m.days_max} أيام`;
        const priceText = m.is_free ? 'مجاني' : `${m.base_price} ر.س`;
        const companiesText = (m.companies || []).map(c => c.name).join('، ') || '—';

        return `<div class="sm-card ${m.status ? '' : 'sm-card-inactive'}">
            <div class="sm-card-header">
                <span class="sm-card-icon">${m.icon || '📦'}</span>
                <div class="sm-card-toggle">
                    <div class="form-check form-switch">
                        <input class="form-check-input" type="checkbox" ${m.status ? 'checked' : ''} onchange="smToggle(${m.id})">
                    </div>
                </div>
            </div>
            <div class="sm-card-body">
                <h6 class="sm-card-name">${m.name_ar}</h6>
                ${m.name_en ? `<span class="sm-card-name-en">${m.name_en}</span>` : ''}
                <span class="sm-type-badge sm-type-${m.shipping_type}">${typeLabels[m.shipping_type] || m.shipping_type}</span>
            </div>
            <div class="sm-card-meta">
                <div class="sm-meta-item"><i class="fa-solid fa-clock"></i> ${deliveryText}</div>
                <div class="sm-meta-item"><i class="fa-solid fa-tag"></i> ${priceText}</div>
                <div class="sm-meta-item"><i class="fa-solid fa-building"></i> ${companiesText}</div>
            </div>
            <div class="sm-card-actions">
                <button class="sm-action-btn sm-edit" onclick="smOpenEdit(${m.id})" title="تعديل"><i class="fa-solid fa-pen"></i></button>
                <button class="sm-action-btn sm-dup" onclick="smDuplicate(${m.id})" title="نسخ"><i class="fa-solid fa-copy"></i></button>
                <button class="sm-action-btn sm-del" onclick="smOpenDelete(${m.id})" title="حذف"><i class="fa-solid fa-trash"></i></button>
            </div>
        </div>`;
    }).join('');
}

function smGoPhase(phase) {
    smCurrentPhase = phase;
    document.getElementById('sm-phase-1').style.display = phase === 1 ? 'block' : 'none';
    document.getElementById('sm-phase-2').style.display = phase === 2 ? 'block' : 'none';
    document.getElementById('sm-phase-ind-1').classList.toggle('active', phase === 1);
    document.getElementById('sm-phase-ind-2').classList.toggle('active', phase === 2);
    document.getElementById('sm-next-btn').style.display = phase === 1 ? 'inline-block' : 'none';
    document.getElementById('sm-back-btn').style.display = phase === 2 ? 'inline-block' : 'none';
    document.getElementById('sm-save-btn').style.display = phase === 2 ? 'inline-block' : 'none';
}

function smOpenAdd() {
    document.getElementById('sm-edit-id').value = '';
    document.getElementById('smModalTitle').textContent = 'إضافة طريقة شحن';
    ['sm-name-ar', 'sm-name-en', 'sm-desc-ar'].forEach(id => document.getElementById(id).value = '');
    document.getElementById('sm-icon').value = '📦';
    document.getElementById('sm-shipping-type').value = 'standard';
    document.getElementById('sm-days-min').value = 1;
    document.getElementById('sm-days-max').value = 5;
    document.getElementById('sm-time-slot').checked = false;
    document.getElementById('sm-signature').checked = false;
    document.getElementById('sm-free').checked = false;
    document.getElementById('sm-min-order').value = '';
    document.getElementById('sm-max-weight').value = '';
    document.getElementById('sm-base-price').value = 0;
    document.getElementById('sm-price-kg').value = 0;
    document.getElementById('sm-display-order').value = 0;
    document.getElementById('sm-status').checked = true;
    document.getElementById('sm-pricing-row').style.display = 'flex';
    smRenderCheckboxes();
    smGoPhase(1);
    new bootstrap.Modal(document.getElementById('smMethodModal')).show();
}

function smQuickAdd(type, icon, nameAr, nameEn, dMin, dMax) {
    smOpenAdd();
    document.getElementById('sm-name-ar').value = nameAr;
    document.getElementById('sm-name-en').value = nameEn;
    document.getElementById('sm-icon').value = icon;
    document.getElementById('sm-shipping-type').value = type;
    document.getElementById('sm-days-min').value = dMin;
    document.getElementById('sm-days-max').value = dMax;
    if (type === 'pickup') {
        document.getElementById('sm-free').checked = true;
        document.getElementById('sm-pricing-row').style.display = 'none';
    }
}

function smOpenEdit(id) {
    const m = smAllMethods.find(x => x.id === id);
    if (!m) return;
    document.getElementById('sm-edit-id').value = id;
    document.getElementById('smModalTitle').textContent = 'تعديل طريقة الشحن';
    document.getElementById('sm-name-ar').value = m.name_ar || '';
    document.getElementById('sm-name-en').value = m.name_en || '';
    document.getElementById('sm-icon').value = m.icon || '📦';
    document.getElementById('sm-shipping-type').value = m.shipping_type || 'standard';
    document.getElementById('sm-desc-ar').value = m.description_ar || '';
    document.getElementById('sm-days-min').value = m.days_min || 0;
    document.getElementById('sm-days-max').value = m.days_max || 0;
    document.getElementById('sm-time-slot').checked = !!m.allow_time_slot;
    document.getElementById('sm-signature').checked = !!m.requires_signature;
    document.getElementById('sm-free').checked = !!m.is_free;
    document.getElementById('sm-min-order').value = m.min_order_amount || '';
    document.getElementById('sm-max-weight').value = m.max_weight || '';
    document.getElementById('sm-base-price').value = m.base_price || 0;
    document.getElementById('sm-price-kg').value = m.price_per_kg || 0;
    document.getElementById('sm-display-order').value = m.display_order || 0;
    document.getElementById('sm-status').checked = m.status !== false;
    document.getElementById('sm-pricing-row').style.display = m.is_free ? 'none' : 'flex';
    smRenderCheckboxes(m.companies?.map(c => c.id) || [], m.zones?.map(z => z.id) || []);
    smGoPhase(1);
    new bootstrap.Modal(document.getElementById('smMethodModal')).show();
}

function smRenderCheckboxes(selCompanies = [], selZones = []) {
    const cContainer = document.getElementById('sm-companies-list');
    const zContainer = document.getElementById('sm-zones-list');

    cContainer.innerHTML = smCompanies.length === 0 ? '<p class="text-muted small">لا توجد شركات</p>' :
        smCompanies.map(c => `<label class="sm-checkbox-card"><input type="checkbox" name="company" value="${c.id}" ${selCompanies.includes(c.id) ? 'checked' : ''}><span>${c.name}</span></label>`).join('');

    zContainer.innerHTML = smZones.length === 0 ? '<p class="text-muted small">لا توجد مناطق</p>' :
        smZones.map(z => `<label class="sm-checkbox-card"><input type="checkbox" name="zone" value="${z.id}" ${selZones.includes(z.id) ? 'checked' : ''}><span>${z.name_ar}</span></label>`).join('');
}

async function smSaveMethod() {
    const nameAr = document.getElementById('sm-name-ar').value.trim();
    if (!nameAr) { smShowToast('يرجى إدخال اسم الطريقة بالعربية', 'error'); return; }

    const editId = document.getElementById('sm-edit-id').value;
    const body = {
        name_ar: nameAr,
        name_en: document.getElementById('sm-name-en').value.trim(),
        icon: document.getElementById('sm-icon').value,
        shipping_type: document.getElementById('sm-shipping-type').value,
        description_ar: document.getElementById('sm-desc-ar').value.trim(),
        days_min: parseInt(document.getElementById('sm-days-min').value) || 0,
        days_max: parseInt(document.getElementById('sm-days-max').value) || 0,
        allow_time_slot: document.getElementById('sm-time-slot').checked,
        requires_signature: document.getElementById('sm-signature').checked,
        is_free: document.getElementById('sm-free').checked,
        min_order_amount: parseFloat(document.getElementById('sm-min-order').value) || null,
        max_weight: parseFloat(document.getElementById('sm-max-weight').value) || null,
        base_price: parseFloat(document.getElementById('sm-base-price').value) || 0,
        price_per_kg: parseFloat(document.getElementById('sm-price-kg').value) || 0,
        display_order: parseInt(document.getElementById('sm-display-order').value) || 0,
        status: document.getElementById('sm-status').checked,
        company_ids: [...document.querySelectorAll('#sm-companies-list input[name="company"]:checked')].map(cb => parseInt(cb.value)),
        zone_ids: [...document.querySelectorAll('#sm-zones-list input[name="zone"]:checked')].map(cb => parseInt(cb.value)),
    };

    const btn = document.getElementById('sm-save-btn');
    btn.disabled = true;
    btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin me-1"></i> جاري الحفظ...';

    try {
        const url = editId ? `/api/shipping-methods/${editId}` : '/api/shipping-methods';
        const method = editId ? 'PUT' : 'POST';
        const res = await fetch(url, { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
        const data = await res.json();
        if (data.success) {
            smShowToast(editId ? 'تم التحديث بنجاح' : 'تم الإضافة بنجاح', 'success');
            bootstrap.Modal.getInstance(document.getElementById('smMethodModal'))?.hide();
            await smLoadMethods();
        } else {
            smShowToast(data.detail || 'خطأ', 'error');
        }
    } catch (e) { smShowToast('حدث خطأ', 'error'); }
    finally {
        btn.disabled = false;
        btn.innerHTML = '<i class="fa-solid fa-check me-1"></i> حفظ';
    }
}

async function smToggle(id) {
    try {
        await fetch(`/api/shipping-methods/${id}/toggle`, { method: 'PATCH' });
        const m = smAllMethods.find(x => x.id === id);
        if (m) m.status = !m.status;
        smShowToast('تم تحديث الحالة', 'success');
    } catch (e) { smShowToast('خطأ', 'error'); smRender(); }
}

async function smDuplicate(id) {
    const m = smAllMethods.find(x => x.id === id);
    if (!m) return;
    smOpenEdit(id);
    document.getElementById('sm-edit-id').value = '';
    document.getElementById('smModalTitle').textContent = 'نسخ طريقة الشحن';
    document.getElementById('sm-name-ar').value = m.name_ar + ' (نسخة)';
}

function smOpenDelete(id) {
    smDeleteId = id;
    new bootstrap.Modal(document.getElementById('smDeleteModal')).show();
}

async function smConfirmDelete() {
    if (!smDeleteId) return;
    try {
        const res = await fetch(`/api/shipping-methods/${smDeleteId}`, { method: 'DELETE' });
        const data = await res.json();
        if (data.success) {
            smShowToast('تم الحذف بنجاح', 'success');
            bootstrap.Modal.getInstance(document.getElementById('smDeleteModal'))?.hide();
            await smLoadMethods();
        }
    } catch (e) { smShowToast('خطأ أثناء الحذف', 'error'); }
    smDeleteId = null;
}

function smShowToast(message, type = 'success') {
    if (typeof showNotification === 'function') { showNotification(message, type); return; }
    const t = document.createElement('div');
    t.className = `sm-toast sm-toast-${type}`;
    t.innerHTML = `<i class="fa-solid fa-${type === 'success' ? 'check-circle' : 'exclamation-circle'} me-2"></i>${message}`;
    document.body.appendChild(t);
    requestAnimationFrame(() => t.classList.add('show'));
    setTimeout(() => { t.classList.remove('show'); setTimeout(() => t.remove(), 300); }, 3000);
}

window.smOpenAdd = smOpenAdd;
window.smOpenEdit = smOpenEdit;
window.smToggle = smToggle;
window.smDuplicate = smDuplicate;
window.smOpenDelete = smOpenDelete;
window.smConfirmDelete = smConfirmDelete;
window.smSaveMethod = smSaveMethod;
window.smGoPhase = smGoPhase;
window.smQuickAdd = smQuickAdd;
