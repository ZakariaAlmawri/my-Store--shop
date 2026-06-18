/**
 * Shipping Settings — SPA client logic
 * Settings save/load + Free shipping rules CRUD
 */
document.addEventListener('DOMContentLoaded', () => ssInit());

let ssRules = [];

async function ssInit() {
    await Promise.all([ssLoadSettings(), ssLoadRules()]);
}

// ═══════════════════════════════════════════════════════════════
// SETTINGS LOAD/SAVE
// ═══════════════════════════════════════════════════════════════

async function ssLoadSettings() {
    try {
        const res = await fetch('/api/shipping-settings');
        const data = await res.json();
        const settings = data.settings || {};

        // Apply values to inputs
        document.querySelectorAll('[data-key]').forEach(el => {
            const key = el.dataset.key;
            const fullKey = key;
            const parts = key.split('.');
            const group = parts[0];
            const field = parts.slice(1).join('.');
            const groupSettings = settings[group] || {};
            const savedVal = groupSettings[fullKey];

            if (savedVal !== undefined && savedVal !== null) {
                if (el.type === 'checkbox') {
                    el.checked = savedVal === 'true' || savedVal === true;
                } else {
                    el.value = savedVal;
                }
            }
        });
    } catch (e) {
        console.error('Error loading settings:', e);
    }
}

async function ssSaveSettings(group) {
    const settings = {};
    settings[group] = {};

    document.querySelectorAll(`[data-key^="${group}."]`).forEach(el => {
        const key = el.dataset.key;
        if (el.type === 'checkbox') {
            settings[group][key] = el.checked;
        } else {
            settings[group][key] = el.value;
        }
    });

    try {
        const res = await fetch('/api/shipping-settings', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ settings }),
        });
        const data = await res.json();
        if (data.success) {
            ssShowToast('تم حفظ الإعدادات بنجاح', 'success');
        } else {
            ssShowToast('حدث خطأ أثناء الحفظ', 'error');
        }
    } catch (e) {
        ssShowToast('حدث خطأ في الاتصال', 'error');
    }
}

// ═══════════════════════════════════════════════════════════════
// FREE SHIPPING RULES
// ═══════════════════════════════════════════════════════════════

async function ssLoadRules() {
    try {
        const res = await fetch('/api/shipping-free-rules');
        const data = await res.json();
        ssRules = data.rules || [];
        ssRenderRules();
    } catch (e) {
        console.error('Error loading rules:', e);
    }
}

function ssRenderRules() {
    const tbody = document.getElementById('ss-rules-tbody');
    const empty = document.getElementById('ss-rules-empty');

    if (ssRules.length === 0) {
        tbody.innerHTML = '';
        empty.style.display = 'block';
        return;
    }

    empty.style.display = 'none';
    const conditionLabels = {
        min_order: 'حد أدنى للطلب',
        product: 'منتج محدد',
        category: 'فئة محددة',
        customer_group: 'مجموعة عملاء',
    };

    tbody.innerHTML = ssRules.map(r => `
        <tr>
            <td class="fw-semibold">${r.name}</td>
            <td><span class="badge bg-light text-dark">${conditionLabels[r.condition_type] || r.condition_type}</span></td>
            <td>${r.condition_value || '—'}</td>
            <td>${r.priority}</td>
            <td>
                <span class="badge ${r.is_active ? 'bg-success' : 'bg-secondary'}">${r.is_active ? 'مفعّل' : 'معطّل'}</span>
            </td>
            <td>
                <div class="d-flex gap-1">
                    <button class="btn btn-sm btn-light" onclick="ssEditRule(${r.id})" title="تعديل"><i class="fa-solid fa-pen text-primary"></i></button>
                    <button class="btn btn-sm btn-light" onclick="ssDeleteRule(${r.id})" title="حذف"><i class="fa-solid fa-trash text-danger"></i></button>
                </div>
            </td>
        </tr>
    `).join('');
}

function ssOpenAddRule() {
    document.getElementById('ss-rule-id').value = '';
    document.getElementById('ssRuleTitle').textContent = 'إضافة قاعدة شحن مجاني';
    document.getElementById('ss-rule-name').value = '';
    document.getElementById('ss-rule-condition').value = 'min_order';
    document.getElementById('ss-rule-value').value = '';
    document.getElementById('ss-rule-priority').value = 0;
    document.getElementById('ss-rule-active').checked = true;
    new bootstrap.Modal(document.getElementById('ssRuleModal')).show();
}

function ssEditRule(id) {
    const r = ssRules.find(x => x.id === id);
    if (!r) return;
    document.getElementById('ss-rule-id').value = id;
    document.getElementById('ssRuleTitle').textContent = 'تعديل القاعدة';
    document.getElementById('ss-rule-name').value = r.name;
    document.getElementById('ss-rule-condition').value = r.condition_type;
    document.getElementById('ss-rule-value').value = r.condition_value || '';
    document.getElementById('ss-rule-priority').value = r.priority;
    document.getElementById('ss-rule-active').checked = r.is_active;
    new bootstrap.Modal(document.getElementById('ssRuleModal')).show();
}

async function ssSaveRule() {
    const editId = document.getElementById('ss-rule-id').value;
    const body = {
        name: document.getElementById('ss-rule-name').value.trim(),
        condition_type: document.getElementById('ss-rule-condition').value,
        condition_value: document.getElementById('ss-rule-value').value.trim(),
        priority: parseInt(document.getElementById('ss-rule-priority').value) || 0,
        is_active: document.getElementById('ss-rule-active').checked,
    };

    if (!body.name) { ssShowToast('يرجى إدخال اسم القاعدة', 'error'); return; }

    try {
        const url = editId ? `/api/shipping-free-rules/${editId}` : '/api/shipping-free-rules';
        const method = editId ? 'PUT' : 'POST';
        const res = await fetch(url, { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
        const data = await res.json();
        if (data.success) {
            ssShowToast(editId ? 'تم تحديث القاعدة' : 'تم إضافة القاعدة', 'success');
            bootstrap.Modal.getInstance(document.getElementById('ssRuleModal'))?.hide();
            await ssLoadRules();
        }
    } catch (e) { ssShowToast('خطأ', 'error'); }
}

async function ssDeleteRule(id) {
    if (!confirm('هل أنت متأكد من حذف هذه القاعدة؟')) return;
    try {
        const res = await fetch(`/api/shipping-free-rules/${id}`, { method: 'DELETE' });
        const data = await res.json();
        if (data.success) {
            ssShowToast('تم حذف القاعدة', 'success');
            await ssLoadRules();
        }
    } catch (e) { ssShowToast('خطأ', 'error'); }
}

function ssShowToast(message, type = 'success') {
    if (typeof showNotification === 'function') { showNotification(message, type); return; }
    const t = document.createElement('div');
    t.className = `ss-toast ss-toast-${type}`;
    t.innerHTML = `<i class="fa-solid fa-${type === 'success' ? 'check-circle' : 'exclamation-circle'} me-2"></i>${message}`;
    document.body.appendChild(t);
    requestAnimationFrame(() => t.classList.add('show'));
    setTimeout(() => { t.classList.remove('show'); setTimeout(() => t.remove(), 300); }, 3000);
}

window.ssSaveSettings = ssSaveSettings;
window.ssOpenAddRule = ssOpenAddRule;
window.ssEditRule = ssEditRule;
window.ssSaveRule = ssSaveRule;
window.ssDeleteRule = ssDeleteRule;
