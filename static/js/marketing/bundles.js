/**
 * bundles.js — Promotional Bundles Form Logic
 * Handles: offer type toggling, selection modals, preview, submission, edit loading
 */

// ========================= State =========================
let triggerProducts = [];   // { id, name }
let triggerCategories = []; // { id, name }
let rewardProducts = [];    // { id, name }
let tempTriggerChecked = new Set();
let tempRewardChecked = new Set();

// ========================= Init =========================
document.addEventListener('DOMContentLoaded', () => {
    toggleOfferType();
    toggleTriggerType();
    initCharCounters();
    initDateDefaults();

    // Edit mode
    if (typeof EDIT_BUNDLE_ID !== 'undefined' && EDIT_BUNDLE_ID) {
        loadBundleData(EDIT_BUNDLE_ID);
    }

    // Form submission
    document.getElementById('bundleForm').addEventListener('submit', handleSubmit);
});

// ========================= Offer Type Toggle =========================
function toggleOfferType() {
    const type = document.querySelector('input[name="offer_type"]:checked')?.value;
    const discountSection = document.getElementById('discountValueSection');
    const rewardCard = document.getElementById('rewardCard');
    const label = document.getElementById('discountLabel');
    const addon = document.getElementById('discountAddon');

    if (type === 'free_product') {
        discountSection.style.display = 'none';
        rewardCard.style.display = 'block';
    } else {
        discountSection.style.display = 'block';
        rewardCard.style.display = 'none';
        if (type === 'percentage') {
            label.textContent = 'النسبة المئوية';
            addon.textContent = '%';
        } else {
            label.textContent = 'مبلغ الخصم';
            addon.textContent = 'ر.س';
        }
    }
}

// ========================= Trigger Type Toggle =========================
function toggleTriggerType() {
    const type = document.querySelector('input[name="trigger_type"]:checked')?.value;
    const title = document.getElementById('triggerSelectionTitle');
    const browseLabel = document.getElementById('triggerBrowseLabel');
    const modalTitle = document.getElementById('triggerModalTitle');

    if (type === 'specific_categories') {
        title.textContent = 'التصنيفات المختارة';
        browseLabel.textContent = 'تصفح التصنيفات';
        if (modalTitle) modalTitle.textContent = 'اختيار التصنيفات';
    } else {
        title.textContent = 'المنتجات المختارة';
        browseLabel.textContent = 'تصفح المنتجات';
        if (modalTitle) modalTitle.textContent = 'اختيار المنتجات';
    }
    renderTriggerTags();
}

// ========================= Character Counters =========================
function initCharCounters() {
    document.querySelectorAll('input[maxlength], textarea[maxlength]').forEach(el => {
        const counter = el.parentElement.querySelector('.char-count') ||
            el.closest('.col-md-6')?.querySelector('.char-count');
        if (counter) {
            counter.textContent = el.value.length;
            el.addEventListener('input', () => counter.textContent = el.value.length);
        }
    });
}

// ========================= Date Defaults =========================
function initDateDefaults() {
    const fromField = document.querySelector('input[name="valid_from_date"]');
    if (fromField && !fromField.value) {
        fromField.value = new Date().toISOString().split('T')[0];
    }
}

// ========================= Selection Tags Rendering =========================
function renderTriggerTags() {
    const container = document.getElementById('triggerItemsContainer');
    const type = document.querySelector('input[name="trigger_type"]:checked')?.value;
    const items = type === 'specific_categories' ? triggerCategories : triggerProducts;

    if (items.length === 0) {
        container.innerHTML = '<span class="text-muted small">لم يتم اختيار عناصر بعد.</span>';
        return;
    }
    container.innerHTML = items.map(item => `
        <span class="selected-tag">
            <i class="fa-solid ${type === 'specific_categories' ? 'fa-folder' : 'fa-box'} text-muted"></i>
            ${item.name}
            <span class="remove-tag" onclick="removeTriggerItem('${item.id}')"><i class="fa-solid fa-xmark"></i></span>
        </span>
    `).join('');
}

function renderRewardTags() {
    const container = document.getElementById('rewardItemsContainer');
    if (rewardProducts.length === 0) {
        container.innerHTML = '<span class="text-muted small">لم يتم اختيار عناصر بعد.</span>';
        return;
    }
    container.innerHTML = rewardProducts.map(p => `
        <span class="selected-tag">
            <i class="fa-solid fa-gift text-success"></i>
            ${p.name}
            <span class="remove-tag" onclick="removeRewardItem('${p.id}')"><i class="fa-solid fa-xmark"></i></span>
        </span>
    `).join('');
}

function removeTriggerItem(id) {
    const type = document.querySelector('input[name="trigger_type"]:checked')?.value;
    if (type === 'specific_categories') {
        triggerCategories = triggerCategories.filter(c => c.id !== id);
    } else {
        triggerProducts = triggerProducts.filter(p => p.id !== id);
    }
    renderTriggerTags();
}

function removeRewardItem(id) {
    rewardProducts = rewardProducts.filter(p => p.id !== id);
    renderRewardTags();
}

// ========================= Selection Modals =========================
function openTriggerModal() {
    tempTriggerChecked = new Set();
    const type = document.querySelector('input[name="trigger_type"]:checked')?.value;
    const existing = type === 'specific_categories' ? triggerCategories : triggerProducts;
    existing.forEach(i => tempTriggerChecked.add(i.id));

    document.getElementById('triggerSearchInput').value = '';
    const list = document.getElementById('triggerItemsList');
    list.innerHTML = '<div class="text-center p-4 text-muted">ابدأ البحث للعثور على العناصر</div>';

    const modal = new bootstrap.Modal(document.getElementById('triggerModal'));
    modal.show();
    loadTriggerSearchItems();
}

function openRewardModal() {
    tempRewardChecked = new Set();
    rewardProducts.forEach(p => tempRewardChecked.add(p.id));

    document.getElementById('rewardSearchInput').value = '';
    const list = document.getElementById('rewardItemsList');
    list.innerHTML = '<div class="text-center p-4 text-muted">ابدأ البحث للعثور على المنتجات</div>';

    const modal = new bootstrap.Modal(document.getElementById('rewardModal'));
    modal.show();
    loadRewardSearchItems();
}

async function loadTriggerSearchItems() {
    const type = document.querySelector('input[name="trigger_type"]:checked')?.value;
    const query = document.getElementById('triggerSearchInput').value.trim();
    const list = document.getElementById('triggerItemsList');

    list.innerHTML = '<div class="text-center p-4 text-muted"><i class="fa-solid fa-spinner fa-spin me-2"></i>جار التحميل...</div>';

    try {
        let items = [];
        const endpoint = type === 'specific_categories'
            ? '/api/marketing/util/search-categories'
            : '/api/marketing/util/search-products';
        const url = query ? `${endpoint}?q=${encodeURIComponent(query)}` : endpoint;
        const res = await fetch(url);
        if (res.ok) items = await res.json();

        if (items.length === 0) {
            list.innerHTML = '<div class="text-center p-4 text-muted">لا توجد نتائج. يمكنك إضافة عناصر يدوياً.</div>';
            renderManualAddSection(list, 'trigger');
            return;
        }

        list.innerHTML = items.map(item => `
            <div class="modal-item">
                <input type="checkbox" class="form-check-input trigger-item-check" 
                    value="${item.id}" data-name="${item.name || ''}"
                    ${tempTriggerChecked.has(String(item.id)) ? 'checked' : ''}
                    onchange="toggleTempTrigger(this)">
                <div class="modal-item-img"><i class="fa-solid ${type === 'specific_categories' ? 'fa-folder' : 'fa-shirt'}"></i></div>
                <div class="modal-item-info">
                    <div class="modal-item-name">${item.name || 'عنصر'}</div>
                </div>
            </div>
        `).join('');
    } catch (e) {
        console.error('Error loading items:', e);
        list.innerHTML = '<div class="text-center p-4 text-muted">لا يمكن الوصول لقائمة العناصر حالياً.</div>';
        renderManualAddSection(list, 'trigger');
    }
}

async function loadRewardSearchItems() {
    const query = document.getElementById('rewardSearchInput').value.trim();
    const list = document.getElementById('rewardItemsList');

    list.innerHTML = '<div class="text-center p-4 text-muted"><i class="fa-solid fa-spinner fa-spin me-2"></i>جار التحميل...</div>';

    try {
        const url = query
            ? `/api/marketing/util/search-products?q=${encodeURIComponent(query)}`
            : '/api/marketing/util/search-products';
        const res = await fetch(url);
        let items = [];
        if (res.ok) items = await res.json();

        if (items.length === 0) {
            list.innerHTML = '<div class="text-center p-4 text-muted">لا توجد نتائج. يمكنك إضافة عناصر يدوياً.</div>';
            renderManualAddSection(list, 'reward');
            return;
        }

        list.innerHTML = items.map(item => `
            <div class="modal-item">
                <input type="checkbox" class="form-check-input reward-item-check" 
                    value="${item.id}" data-name="${item.name || ''}"
                    ${tempRewardChecked.has(String(item.id)) ? 'checked' : ''}
                    onchange="toggleTempReward(this)">
                <div class="modal-item-img"><i class="fa-solid fa-shirt"></i></div>
                <div class="modal-item-info">
                    <div class="modal-item-name">${item.name || 'منتج'}</div>
                </div>
            </div>
        `).join('');
    } catch (e) {
        console.error('Error loading reward products:', e);
        list.innerHTML = '<div class="text-center p-4 text-muted">لا يمكن الوصول لقائمة المنتجات حالياً.</div>';
        renderManualAddSection(list, 'reward');
    }
}

function renderManualAddSection(container, mode) {
    const existingManual = container.querySelector('.manual-add-section');
    if (existingManual) return;

    const div = document.createElement('div');
    div.className = 'manual-add-section p-3 border-top';
    div.innerHTML = `
        <p class="small text-muted mb-2">أضف عنصر يدوياً:</p>
        <div class="input-group">
            <input type="text" class="form-control form-control-sm" placeholder="اسم العنصر" id="${mode}ManualName">
            <input type="text" class="form-control form-control-sm" placeholder="معرف العنصر" id="${mode}ManualId">
            <button type="button" class="btn btn-outline-primary btn-sm" onclick="addManualItem('${mode}')">إضافة</button>
        </div>
    `;
    container.appendChild(div);
}

function addManualItem(mode) {
    const name = document.getElementById(`${mode}ManualName`).value.trim();
    const id = document.getElementById(`${mode}ManualId`).value.trim() || 'manual_' + Date.now();

    if (!name) return;

    if (mode === 'trigger') {
        const type = document.querySelector('input[name="trigger_type"]:checked')?.value;
        const item = { id, name };
        if (type === 'specific_categories') {
            if (!triggerCategories.find(c => c.id === id)) triggerCategories.push(item);
        } else {
            if (!triggerProducts.find(p => p.id === id)) triggerProducts.push(item);
        }
        renderTriggerTags();
    } else {
        if (!rewardProducts.find(p => p.id === id)) rewardProducts.push({ id, name });
        renderRewardTags();
    }

    document.getElementById(`${mode}ManualName`).value = '';
    document.getElementById(`${mode}ManualId`).value = '';
}

function toggleTempTrigger(el) {
    if (el.checked) tempTriggerChecked.add(el.value);
    else tempTriggerChecked.delete(el.value);
}
function toggleTempReward(el) {
    if (el.checked) tempRewardChecked.add(el.value);
    else tempRewardChecked.delete(el.value);
}

function searchTriggerItems() { loadTriggerSearchItems(); }
function searchRewardItems() { loadRewardSearchItems(); }

function confirmTriggerSelection() {
    const type = document.querySelector('input[name="trigger_type"]:checked')?.value;
    const checks = document.querySelectorAll('.trigger-item-check:checked');

    const selected = [];
    checks.forEach(ch => selected.push({ id: ch.value, name: ch.dataset.name || ch.value }));

    if (type === 'specific_categories') {
        // Merge with existing manual items
        const manualItems = triggerCategories.filter(c => !checks.length || !Array.from(checks).some(ch => ch.value === c.id));
        triggerCategories = [...selected, ...triggerCategories.filter(c => c.id.startsWith('manual_'))];
    } else {
        triggerProducts = [...selected, ...triggerProducts.filter(p => p.id.startsWith('manual_'))];
    }

    renderTriggerTags();
    bootstrap.Modal.getInstance(document.getElementById('triggerModal'))?.hide();
}

function confirmRewardSelection() {
    const checks = document.querySelectorAll('.reward-item-check:checked');
    const selected = [];
    checks.forEach(ch => selected.push({ id: ch.value, name: ch.dataset.name || ch.value }));
    rewardProducts = [...selected, ...rewardProducts.filter(p => p.id.startsWith('manual_'))];
    renderRewardTags();
    bootstrap.Modal.getInstance(document.getElementById('rewardModal'))?.hide();
}

// ========================= Preview Modal =========================
function showPreviewModal() {
    const type = document.querySelector('input[name="offer_type"]:checked')?.value;
    const value = document.querySelector('input[name="discount_value"]')?.value;
    const nameAr = document.querySelector('input[name="name_ar"]')?.value || 'عرض خاص';

    const badge = document.getElementById('previewBadge');
    const label = document.getElementById('previewOfferLabel');
    const price = document.getElementById('previewNewPrice');

    if (type === 'percentage') {
        badge.textContent = `خصم ${value || 0}%`;
        label.innerHTML = `🔥 ${nameAr} — خصم ${value || 0}%`;
        const newPrice = 200 - (200 * (parseFloat(value) || 0) / 100);
        price.textContent = newPrice.toFixed(0) + ' ر.س';
    } else if (type === 'fixed_amount') {
        badge.textContent = `خصم ${value || 0} ر.س`;
        label.innerHTML = `🔥 ${nameAr} — خصم ${value || 0} ر.س`;
        const newPrice = 200 - (parseFloat(value) || 0);
        price.textContent = Math.max(0, newPrice).toFixed(0) + ' ر.س';
    } else {
        badge.textContent = 'هدية مجانية';
        label.innerHTML = `🎁 ${nameAr} — اشتر واحصل على المنتج مجاناً!`;
        price.textContent = '200 ر.س';
    }

    const modal = new bootstrap.Modal(document.getElementById('previewModal'));
    modal.show();
}

// ========================= Form Submission =========================
async function handleSubmit(event) {
    event.preventDefault();

    const form = event.target;
    const type = document.querySelector('input[name="offer_type"]:checked')?.value;
    const triggerType = document.querySelector('input[name="trigger_type"]:checked')?.value;

    // Build dates
    const fromDate = form.querySelector('[name=valid_from_date]').value;
    const fromTime = form.querySelector('[name=valid_from_time]').value || '00:00';
    const untilDate = form.querySelector('[name=valid_until_date]').value;
    const untilTime = form.querySelector('[name=valid_until_time]').value || '23:59';

    const payload = {
        name_ar: form.querySelector('[name=name_ar]').value,
        name_en: form.querySelector('[name=name_en]').value || null,
        description_ar: form.querySelector('[name=description_ar]').value || null,
        description_en: form.querySelector('[name=description_en]').value || null,
        offer_type: type,
        discount_value: type !== 'free_product' ? parseFloat(form.querySelector('[name=discount_value]').value) || 0 : null,
        valid_from: fromDate ? `${fromDate}T${fromTime}:00` : null,
        valid_until: untilDate ? `${untilDate}T${untilTime}:00` : null,
        is_active: true,
        trigger_type: triggerType,
        trigger_quantity: parseInt(form.querySelector('[name=trigger_quantity]').value) || 1,
        reward_quantity: type === 'free_product' ? parseInt(form.querySelector('[name=reward_quantity]').value) || 1 : null,
        exclude_discounted: form.querySelector('[name=exclude_discounted]')?.checked || false,
        usage_limit: parseInt(form.querySelector('[name=usage_limit]').value) || null,
        usage_limit_per_user: parseInt(form.querySelector('[name=usage_limit_per_user]').value) || null,
        sales_channels: {
            web: form.querySelector('[name=channel_web]').checked,
            app: form.querySelector('[name=channel_app]').checked,
            pos: form.querySelector('[name=channel_pos]').checked,
        },
        trigger_product_ids: triggerType === 'specific_products' ? triggerProducts.map(p => p.id) : [],
        trigger_category_ids: triggerType === 'specific_categories' ? triggerCategories.map(c => c.id) : [],
        reward_product_ids: type === 'free_product' ? rewardProducts.map(p => p.id) : [],
    };

    const isEdit = typeof EDIT_BUNDLE_ID !== 'undefined' && EDIT_BUNDLE_ID;
    const url = isEdit ? `/api/marketing/bundles/${EDIT_BUNDLE_ID}` : '/api/marketing/bundles';
    const method = isEdit ? 'PUT' : 'POST';

    try {
        const res = await fetch(url, {
            method,
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        if (!res.ok) {
            const err = await res.json();
            alert('حدث خطأ: ' + (err.detail || JSON.stringify(err)));
            return;
        }
        window.location.href = '/marketing/bundles';
    } catch (e) {
        alert('حدث خطأ غير متوقع: ' + e.message);
    }
}

// ========================= Edit Mode Loader =========================
async function loadBundleData(id) {
    try {
        const res = await fetch(`/api/marketing/bundles/${id}`);
        if (!res.ok) return;
        const data = await res.json();

        // Basic info
        document.querySelector('[name=name_ar]').value = data.name_ar || '';
        document.querySelector('[name=name_en]').value = data.name_en || '';
        document.querySelector('[name=description_ar]').value = data.description_ar || '';
        document.querySelector('[name=description_en]').value = data.description_en || '';

        // Offer type
        const radio = document.querySelector(`input[name=offer_type][value="${data.offer_type}"]`);
        if (radio) { radio.checked = true; toggleOfferType(); }
        if (data.discount_value) document.querySelector('[name=discount_value]').value = data.discount_value;

        // Dates
        if (data.valid_from) {
            const d = new Date(data.valid_from);
            document.querySelector('[name=valid_from_date]').value = d.toISOString().split('T')[0];
            document.querySelector('[name=valid_from_time]').value = d.toTimeString().slice(0, 5);
        }
        if (data.valid_until) {
            const d = new Date(data.valid_until);
            document.querySelector('[name=valid_until_date]').value = d.toISOString().split('T')[0];
            document.querySelector('[name=valid_until_time]').value = d.toTimeString().slice(0, 5);
        }

        // Trigger
        const triggerRadio = document.querySelector(`input[name=trigger_type][value="${data.trigger_type}"]`);
        if (triggerRadio) { triggerRadio.checked = true; toggleTriggerType(); }
        document.querySelector('[name=trigger_quantity]').value = data.trigger_quantity || 1;

        // Populated trigger items
        (data.trigger_product_ids || []).forEach(id => triggerProducts.push({ id, name: 'منتج #' + id }));
        (data.trigger_category_ids || []).forEach(id => triggerCategories.push({ id, name: 'تصنيف #' + id }));
        renderTriggerTags();

        // Reward
        if (data.offer_type === 'free_product') {
            document.querySelector('[name=reward_quantity]').value = data.reward_quantity || 1;
            (data.reward_product_ids || []).forEach(id => rewardProducts.push({ id, name: 'منتج #' + id }));
            renderRewardTags();
        }
        if (data.exclude_discounted) document.querySelector('[name=exclude_discounted]').checked = true;

        // Usage
        if (data.usage_limit) document.querySelector('[name=usage_limit]').value = data.usage_limit;
        if (data.usage_limit_per_user) document.querySelector('[name=usage_limit_per_user]').value = data.usage_limit_per_user;

        // Channels
        if (data.sales_channels) {
            if (data.sales_channels.web === false) document.querySelector('[name=channel_web]').checked = false;
            if (data.sales_channels.app === false) document.querySelector('[name=channel_app]').checked = false;
            if (data.sales_channels.pos) document.querySelector('[name=channel_pos]').checked = true;
        }

    } catch (e) {
        console.error('Error loading bundle data:', e);
    }
}
