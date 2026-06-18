/**
 * Shipping Zones — Full SPA client logic
 * Handles CRUD, filtering, search, toggle, cities drill-down
 */
document.addEventListener('DOMContentLoaded', () => {
    szInit();
});

let szAllZones = [];
let szCountries = [];
let szCompanies = [];
let szCurrentFilter = 'all';
let szDeleteId = null;
let szAvailableCities = [];
let szSelectedCities = [];

async function szInit() {
    // Load data
    await Promise.all([szLoadZones(), szLoadCountries(), szLoadCompanies()]);

    // Filter pills
    document.querySelectorAll('.sz-pill').forEach(pill => {
        pill.addEventListener('click', function () {
            document.querySelectorAll('.sz-pill').forEach(p => p.classList.remove('active'));
            this.classList.add('active');
            szCurrentFilter = this.dataset.filter;
            szRenderTable();
        });
    });

    // Search
    const searchInput = document.getElementById('sz-search');
    let debounceTimer;
    searchInput.addEventListener('input', () => {
        clearTimeout(debounceTimer);
        debounceTimer = setTimeout(() => szRenderTable(), 300);
    });

    // Country change in modal -> load cities
    document.getElementById('sz-country').addEventListener('change', szOnCountryChange);

    // Cities search
    document.getElementById('sz-cities-search').addEventListener('input', szFilterCities);
    document.getElementById('sz-cities-search').addEventListener('focus', () => {
        document.getElementById('sz-cities-dropdown').style.display = 'block';
    });
    document.addEventListener('click', (e) => {
        if (!e.target.closest('#sz-cities-picker')) {
            document.getElementById('sz-cities-dropdown').style.display = 'none';
        }
    });
}

async function szLoadZones() {
    try {
        const res = await fetch('/api/shipping-zones');
        const data = await res.json();
        szAllZones = data.zones || [];
        szRenderTable();
    } catch (e) {
        console.error('Error loading zones:', e);
    }
}

async function szLoadCountries() {
    try {
        const res = await fetch('/api/countries');
        const data = await res.json();
        szCountries = data.countries || [];
        const sel = document.getElementById('sz-country');
        sel.innerHTML = '<option value="">-- اختر الدولة --</option>';
        szCountries.forEach(c => {
            sel.innerHTML += `<option value="${c.code}">${c.flag} ${c.name_ar}</option>`;
        });
    } catch (e) {
        console.error('Error loading countries:', e);
    }
}

async function szLoadCompanies() {
    try {
        const res = await fetch('/api/shipping-companies?status=active&per_page=100');
        const data = await res.json();
        szCompanies = data.companies || [];
    } catch (e) {
        console.error('Error loading companies:', e);
    }
}

function szRenderTable() {
    const skeleton = document.getElementById('sz-skeleton');
    const content = document.getElementById('sz-content');
    const empty = document.getElementById('sz-empty');
    const tbody = document.getElementById('sz-tbody');
    const search = document.getElementById('sz-search').value.trim().toLowerCase();

    skeleton.style.display = 'none';

    let filtered = szAllZones;

    // Filter
    if (szCurrentFilter === 'active') filtered = filtered.filter(z => z.status);
    else if (szCurrentFilter === 'inactive') filtered = filtered.filter(z => !z.status);
    else if (['country', 'region', 'city'].includes(szCurrentFilter)) filtered = filtered.filter(z => z.zone_type === szCurrentFilter);

    // Search
    if (search) {
        filtered = filtered.filter(z =>
            (z.name_ar || '').toLowerCase().includes(search) ||
            (z.name_en || '').toLowerCase().includes(search)
        );
    }

    if (filtered.length === 0) {
        content.style.display = 'none';
        empty.style.display = 'block';
        return;
    }

    empty.style.display = 'none';
    content.style.display = 'block';

    const typeLabels = { country: '🌍 دولة', region: '🗺️ منطقة', city: '🏙️ مدينة' };
    const countryMap = {};
    szCountries.forEach(c => countryMap[c.code] = c);

    tbody.innerHTML = filtered.map(z => {
        const country = countryMap[z.country_code];
        const countryLabel = country ? `${country.flag} ${country.name_ar}` : (z.country_code || '—');
        const companiesHtml = (z.companies || []).slice(0, 3).map(c =>
            `<span class="sz-company-chip">${c.logo_url ? `<img src="${c.logo_url}" alt="">` : '<i class="fa-solid fa-building"></i>'} ${c.name}</span>`
        ).join('') + ((z.companies || []).length > 3 ? `<span class="sz-company-chip sz-more">+${z.companies.length - 3}</span>` : '');

        return `<tr>
            <td>
                <div class="sz-zone-name">
                    <strong>${z.name_ar}</strong>
                    ${z.name_en ? `<span class="text-muted small d-block">${z.name_en}</span>` : ''}
                </div>
            </td>
            <td><span class="sz-type-badge sz-type-${z.zone_type}">${typeLabels[z.zone_type] || z.zone_type}</span></td>
            <td>${countryLabel}</td>
            <td><div class="sz-companies-cell">${companiesHtml || '<span class="text-muted small">—</span>'}</div></td>
            <td><span class="sz-delivery-days">${z.delivery_days_min}-${z.delivery_days_max} أيام</span></td>
            <td>
                <div class="form-check form-switch">
                    <input class="form-check-input" type="checkbox" ${z.status ? 'checked' : ''} onchange="szToggle(${z.id})">
                </div>
            </td>
            <td>
                <div class="sz-actions">
                    <button class="sz-action-btn sz-edit" onclick="szOpenEdit(${z.id})" title="تعديل"><i class="fa-solid fa-pen"></i></button>
                    <button class="sz-action-btn sz-cities" onclick="szViewCities(${z.id})" title="المدن"><i class="fa-solid fa-city"></i></button>
                    <button class="sz-action-btn sz-delete" onclick="szOpenDelete(${z.id})" title="حذف"><i class="fa-solid fa-trash"></i></button>
                </div>
            </td>
        </tr>`;
    }).join('');
}

function szOpenAdd() {
    document.getElementById('sz-edit-id').value = '';
    document.getElementById('szModalTitle').textContent = 'إضافة منطقة شحن جديدة';
    document.getElementById('sz-name-ar').value = '';
    document.getElementById('sz-name-en').value = '';
    document.getElementById('sz-zone-type').value = 'region';
    document.getElementById('sz-country').value = '';
    document.getElementById('sz-days-min').value = 1;
    document.getElementById('sz-days-max').value = 5;
    document.getElementById('sz-sort-order').value = 0;
    document.getElementById('sz-status').checked = true;
    document.getElementById('sz-notes').value = '';
    szSelectedCities = [];
    szRenderSelectedCities();
    szRenderCompanyCheckboxes([]);
    new bootstrap.Modal(document.getElementById('szZoneModal')).show();
}

function szOpenEdit(id) {
    const zone = szAllZones.find(z => z.id === id);
    if (!zone) return;

    document.getElementById('sz-edit-id').value = id;
    document.getElementById('szModalTitle').textContent = 'تعديل منطقة الشحن';
    document.getElementById('sz-name-ar').value = zone.name_ar || '';
    document.getElementById('sz-name-en').value = zone.name_en || '';
    document.getElementById('sz-zone-type').value = zone.zone_type || 'region';
    document.getElementById('sz-country').value = zone.country_code || '';
    document.getElementById('sz-days-min').value = zone.delivery_days_min || 1;
    document.getElementById('sz-days-max').value = zone.delivery_days_max || 5;
    document.getElementById('sz-sort-order').value = zone.sort_order || 0;
    document.getElementById('sz-status').checked = zone.status !== false;
    document.getElementById('sz-notes').value = zone.notes || '';

    // Load cities for the selected country
    szOnCountryChange();
    szSelectedCities = [...(zone.cities || [])];
    szRenderSelectedCities();

    const linkedIds = (zone.companies || []).map(c => c.id);
    szRenderCompanyCheckboxes(linkedIds);

    new bootstrap.Modal(document.getElementById('szZoneModal')).show();
}

function szRenderCompanyCheckboxes(selectedIds = []) {
    const container = document.getElementById('sz-companies-checkboxes');
    if (szCompanies.length === 0) {
        container.innerHTML = '<p class="text-muted small">لا توجد شركات شحن مفعّلة</p>';
        return;
    }
    container.innerHTML = szCompanies.map(c => `
        <label class="sz-checkbox-card">
            <input type="checkbox" value="${c.id}" ${selectedIds.includes(c.id) ? 'checked' : ''}>
            <span>${c.logo_url ? `<img src="${c.logo_url}" alt="" class="sz-company-logo">` : '<i class="fa-solid fa-building me-1"></i>'}${c.name}</span>
        </label>
    `).join('');
}

function szOnCountryChange() {
    const code = document.getElementById('sz-country').value;
    const country = szCountries.find(c => c.code === code);
    szAvailableCities = country ? country.cities : [];
    szFilterCities();
}

function szFilterCities() {
    const search = document.getElementById('sz-cities-search').value.trim().toLowerCase();
    const dropdown = document.getElementById('sz-cities-dropdown');
    let cities = szAvailableCities.filter(c => !szSelectedCities.includes(c));
    if (search) cities = cities.filter(c => c.toLowerCase().includes(search));

    if (cities.length === 0) {
        dropdown.innerHTML = '<div class="sz-city-option text-muted">لا توجد مدن</div>';
    } else {
        dropdown.innerHTML = cities.map(c => `<div class="sz-city-option" onclick="szSelectCity('${c}')">${c}</div>`).join('');
    }
    dropdown.style.display = 'block';
}

function szSelectCity(city) {
    if (!szSelectedCities.includes(city)) {
        szSelectedCities.push(city);
        szRenderSelectedCities();
        szFilterCities();
    }
}

function szRemoveCity(city) {
    szSelectedCities = szSelectedCities.filter(c => c !== city);
    szRenderSelectedCities();
    szFilterCities();
}

function szRenderSelectedCities() {
    const container = document.getElementById('sz-cities-selected');
    container.innerHTML = szSelectedCities.map(c =>
        `<span class="sz-city-tag">${c} <i class="fa-solid fa-xmark" onclick="szRemoveCity('${c}')"></i></span>`
    ).join('');
}

async function szSaveZone() {
    const editId = document.getElementById('sz-edit-id').value;
    const nameAr = document.getElementById('sz-name-ar').value.trim();
    if (!nameAr) { szShowToast('يرجى إدخال اسم المنطقة بالعربية', 'error'); return; }

    const companyIds = [...document.querySelectorAll('#sz-companies-checkboxes input:checked')].map(cb => parseInt(cb.value));

    const body = {
        name_ar: nameAr,
        name_en: document.getElementById('sz-name-en').value.trim(),
        zone_type: document.getElementById('sz-zone-type').value,
        country_code: document.getElementById('sz-country').value,
        cities: szSelectedCities,
        company_ids: companyIds,
        delivery_days_min: parseInt(document.getElementById('sz-days-min').value) || 1,
        delivery_days_max: parseInt(document.getElementById('sz-days-max').value) || 5,
        sort_order: parseInt(document.getElementById('sz-sort-order').value) || 0,
        status: document.getElementById('sz-status').checked,
        notes: document.getElementById('sz-notes').value.trim(),
    };

    const btn = document.getElementById('sz-save-btn');
    btn.disabled = true;
    btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin me-1"></i> جاري الحفظ...';

    try {
        const url = editId ? `/api/shipping-zones/${editId}` : '/api/shipping-zones';
        const method = editId ? 'PUT' : 'POST';
        const res = await fetch(url, {
            method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body)
        });
        const data = await res.json();
        if (data.success) {
            szShowToast(editId ? 'تم تحديث المنطقة بنجاح' : 'تم إضافة المنطقة بنجاح', 'success');
            bootstrap.Modal.getInstance(document.getElementById('szZoneModal'))?.hide();
            await szLoadZones();
        } else {
            szShowToast(data.detail || 'حدث خطأ', 'error');
        }
    } catch (e) {
        szShowToast('حدث خطأ أثناء الحفظ', 'error');
    } finally {
        btn.disabled = false;
        btn.innerHTML = '<i class="fa-solid fa-check me-1"></i> حفظ';
    }
}

async function szToggle(id) {
    try {
        await fetch(`/api/shipping-zones/${id}/toggle`, { method: 'PATCH' });
        const zone = szAllZones.find(z => z.id === id);
        if (zone) zone.status = !zone.status;
        szShowToast('تم تحديث الحالة', 'success');
    } catch (e) {
        szShowToast('حدث خطأ', 'error');
        szRenderTable();
    }
}

function szOpenDelete(id) {
    szDeleteId = id;
    new bootstrap.Modal(document.getElementById('szDeleteModal')).show();
}

async function szConfirmDelete() {
    if (!szDeleteId) return;
    try {
        const res = await fetch(`/api/shipping-zones/${szDeleteId}`, { method: 'DELETE' });
        const data = await res.json();
        if (data.success) {
            szShowToast('تم حذف المنطقة بنجاح', 'success');
            bootstrap.Modal.getInstance(document.getElementById('szDeleteModal'))?.hide();
            await szLoadZones();
        }
    } catch (e) {
        szShowToast('حدث خطأ أثناء الحذف', 'error');
    }
    szDeleteId = null;
}

function szViewCities(id) {
    const zone = szAllZones.find(z => z.id === id);
    if (!zone) return;

    document.getElementById('szCitiesTitle').textContent = `مدن ${zone.name_ar}`;
    const list = document.getElementById('szCitiesList');
    const empty = document.getElementById('szCitiesEmpty');
    const cities = zone.cities || [];

    if (cities.length === 0) {
        list.innerHTML = '';
        empty.style.display = 'block';
    } else {
        empty.style.display = 'none';
        list.innerHTML = cities.map(c => `
            <div class="sz-city-item">
                <i class="fa-solid fa-location-dot text-primary me-2"></i>
                <span>${c}</span>
            </div>
        `).join('');
    }
    new bootstrap.Modal(document.getElementById('szCitiesModal')).show();
}

function szShowToast(message, type = 'success') {
    // Use existing notification system if available, otherwise create simple toast
    if (typeof showNotification === 'function') {
        showNotification(message, type);
        return;
    }
    const toast = document.createElement('div');
    toast.className = `sz-toast sz-toast-${type}`;
    toast.innerHTML = `<i class="fa-solid fa-${type === 'success' ? 'check-circle' : 'exclamation-circle'} me-2"></i>${message}`;
    document.body.appendChild(toast);
    requestAnimationFrame(() => toast.classList.add('show'));
    setTimeout(() => { toast.classList.remove('show'); setTimeout(() => toast.remove(), 300); }, 3000);
}

// Expose
window.szOpenAdd = szOpenAdd;
window.szOpenEdit = szOpenEdit;
window.szToggle = szToggle;
window.szOpenDelete = szOpenDelete;
window.szConfirmDelete = szConfirmDelete;
window.szSaveZone = szSaveZone;
window.szViewCities = szViewCities;
window.szSelectCity = szSelectCity;
window.szRemoveCity = szRemoveCity;
