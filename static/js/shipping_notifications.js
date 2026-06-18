/**
 * Shipping Notifications Management
 */
const eventLabels = {
    picked_up: 'تم استلامه من شركة الشحن',
    in_warehouse: 'الشحنة في المستودع',
    out_for_delivery: 'خرجت الشحنة للتوصيل',
    delivery_attempt: 'محاولة توصيل فاشلة',
    delivered: 'تم التوصيل بنجاح',
    returned: 'تم إعادة الشحنة',
    delayed: 'تأخر في التوصيل',
};

const channelIcons = {
    sms: '<i class="fa-solid fa-comment-sms text-success"></i>',
    email: '<i class="fa-solid fa-envelope text-primary"></i>',
    whatsapp: '<i class="fa-brands fa-whatsapp text-success"></i>',
    push: '<i class="fa-solid fa-bell text-warning"></i>',
};

document.addEventListener('DOMContentLoaded', () => {
    loadTemplates();
    loadLogs();
});

async function loadTemplates() {
    try {
        const res = await fetch('/api/logistics/notification-templates');
        const data = await res.json();
        const list = document.getElementById('templatesList');
        const empty = document.getElementById('templatesEmpty');

        if (!data.templates || data.templates.length === 0) {
            list.innerHTML = '';
            empty.classList.remove('d-none');
            return;
        }
        empty.classList.add('d-none');

        list.innerHTML = data.templates.map(t => {
            const channels = [];
            if (t.sms_enabled) channels.push('<span class="badge bg-success-subtle text-success me-1">SMS</span>');
            if (t.email_enabled) channels.push('<span class="badge bg-primary-subtle text-primary me-1">Email</span>');
            if (t.whatsapp_enabled) channels.push('<span class="badge bg-success-subtle text-success me-1">WhatsApp</span>');
            if (t.push_enabled) channels.push('<span class="badge bg-warning-subtle text-warning me-1">Push</span>');

            return `
                <div class="col-md-6 col-xl-4">
                    <div class="card border-0 shadow-sm h-100">
                        <div class="card-body">
                            <div class="d-flex justify-content-between align-items-start mb-2">
                                <h6 class="mb-0">${t.event_label || eventLabels[t.trigger_event] || t.trigger_event}</h6>
                                <span class="badge ${t.is_active ? 'bg-success' : 'bg-secondary'}">${t.is_active ? 'مفعّل' : 'معطّل'}</span>
                            </div>
                            <p class="small text-muted mb-2">الحدث: <code>${t.trigger_event}</code></p>
                            <div class="mb-3">${channels.join('') || '<span class="text-muted small">لا قنوات مفعّلة</span>'}</div>
                            ${t.send_delay_minutes > 0 ? `<small class="text-muted d-block mb-2"><i class="fa-solid fa-clock me-1"></i>تأخير: ${t.send_delay_minutes} دقيقة</small>` : ''}
                            <div class="d-flex gap-2">
                                <button class="btn btn-sm btn-outline-primary" onclick="editTemplate(${t.id})"><i class="fa-solid fa-pen me-1"></i>تعديل</button>
                                <button class="btn btn-sm btn-outline-info" onclick="previewTemplateById(${t.id})"><i class="fa-solid fa-eye me-1"></i>معاينة</button>
                                <button class="btn btn-sm btn-outline-danger" onclick="deleteTemplate(${t.id})"><i class="fa-solid fa-trash me-1"></i></button>
                            </div>
                        </div>
                    </div>
                </div>
            `;
        }).join('');
    } catch (e) {
        console.error('Error loading templates:', e);
    }
}

async function loadLogs() {
    try {
        const res = await fetch('/api/logistics/notification-logs');
        const data = await res.json();
        const tbody = document.getElementById('logsTable');
        if (!data.logs || data.logs.length === 0) {
            tbody.innerHTML = '<tr><td colspan="6" class="text-center text-muted py-4">لا يوجد سجلات</td></tr>';
            return;
        }
        tbody.innerHTML = data.logs.map(l => `
            <tr>
                <td class="small">${l.created_at ? new Date(l.created_at).toLocaleString('ar-SA') : ''}</td>
                <td><span class="badge bg-light text-dark">${eventLabels[l.event] || l.event}</span></td>
                <td>${channelIcons[l.channel] || ''} ${l.channel}</td>
                <td class="small">${l.recipient}</td>
                <td><span class="badge ${l.status === 'sent' ? 'bg-success' : 'bg-danger'}">${l.status === 'sent' ? 'تم الإرسال' : 'فشل'}</span></td>
                <td class="small text-muted" style="max-width:200px" title="${l.message_preview}">${(l.message_preview || '').substring(0, 40)}...</td>
            </tr>
        `).join('');
    } catch (e) {
        console.error('Error loading logs:', e);
    }
}

let currentFocusedInput = null;
document.querySelectorAll('#templateForm textarea, #templateForm input[type="text"]').forEach(el => {
    el.addEventListener('focus', () => { currentFocusedInput = el; });
});

function insertVar(varName) {
    const tag = `{{${varName}}}`;
    if (currentFocusedInput) {
        const start = currentFocusedInput.selectionStart;
        const end = currentFocusedInput.selectionEnd;
        const val = currentFocusedInput.value;
        currentFocusedInput.value = val.substring(0, start) + tag + val.substring(end);
        currentFocusedInput.focus();
        currentFocusedInput.setSelectionRange(start + tag.length, start + tag.length);
    }
}

function showTemplateEditor(data = null) {
    document.getElementById('editId').value = data ? data.id : '';
    document.getElementById('editorTitle').textContent = data ? 'تعديل قالب الإشعار' : 'إضافة قالب إشعار';
    document.getElementById('triggerEvent').value = data?.trigger_event || '';
    document.getElementById('eventLabel').value = data?.event_label || '';
    document.getElementById('smsEnabled').checked = data?.sms_enabled || false;
    document.getElementById('smsTemplate').value = data?.sms_template || '';
    document.getElementById('emailEnabled').checked = data?.email_enabled || false;
    document.getElementById('emailSubject').value = data?.email_subject || '';
    document.getElementById('emailBody').value = data?.email_body || '';
    document.getElementById('whatsappEnabled').checked = data?.whatsapp_enabled || false;
    document.getElementById('whatsappTemplate').value = data?.whatsapp_template || '';
    document.getElementById('sendDelay').value = data?.send_delay_minutes || 0;
    document.getElementById('isActive').checked = data?.is_active !== false;
    new bootstrap.Modal(document.getElementById('templateModal')).show();
}

async function editTemplate(id) {
    const res = await fetch('/api/logistics/notification-templates');
    const data = await res.json();
    const t = (data.templates || []).find(t => t.id === id);
    if (t) showTemplateEditor(t);
}

async function saveTemplate() {
    const id = document.getElementById('editId').value;
    const payload = {
        trigger_event: document.getElementById('triggerEvent').value,
        event_label: document.getElementById('eventLabel').value,
        sms_enabled: document.getElementById('smsEnabled').checked,
        sms_template: document.getElementById('smsTemplate').value,
        email_enabled: document.getElementById('emailEnabled').checked,
        email_subject: document.getElementById('emailSubject').value,
        email_body: document.getElementById('emailBody').value,
        whatsapp_enabled: document.getElementById('whatsappEnabled').checked,
        whatsapp_template: document.getElementById('whatsappTemplate').value,
        push_enabled: false,
        send_delay_minutes: parseInt(document.getElementById('sendDelay').value) || 0,
        is_active: document.getElementById('isActive').checked,
    };

    const url = id ? `/api/logistics/notification-templates/${id}` : '/api/logistics/notification-templates';
    const method = id ? 'PUT' : 'POST';

    const res = await fetch(url, {
        method,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
    });
    if (res.ok) {
        bootstrap.Modal.getInstance(document.getElementById('templateModal')).hide();
        loadTemplates();
    } else {
        alert('فشل الحفظ');
    }
}

async function deleteTemplate(id) {
    if (!confirm('هل تريد حذف هذا القالب؟')) return;
    await fetch(`/api/logistics/notification-templates/${id}`, { method: 'DELETE' });
    loadTemplates();
}

async function previewTemplateById(id) {
    try {
        const res = await fetch(`/api/logistics/notification-templates/${id}/preview`, { method: 'POST' });
        const data = await res.json();
        document.getElementById('previewContent').innerHTML = `
            <div class="mb-3">
                <h6><i class="fa-solid fa-comment-sms me-1 text-success"></i>SMS</h6>
                <div class="bg-light rounded p-3" dir="rtl">${data.sms || '<span class="text-muted">فارغ</span>'}</div>
            </div>
            <div class="mb-3">
                <h6><i class="fa-solid fa-envelope me-1 text-primary"></i>Email</h6>
                <div class="bg-light rounded p-2 mb-1"><strong>Subject:</strong> ${data.email_subject || ''}</div>
                <div class="bg-light rounded p-3" dir="rtl">${data.email_body || '<span class="text-muted">فارغ</span>'}</div>
            </div>
            <div class="mb-3">
                <h6><i class="fa-brands fa-whatsapp me-1 text-success"></i>WhatsApp</h6>
                <div class="bg-light rounded p-3" dir="rtl">${data.whatsapp || '<span class="text-muted">فارغ</span>'}</div>
            </div>
        `;
        new bootstrap.Modal(document.getElementById('previewModal')).show();
    } catch (e) {
        alert('خطأ في المعاينة');
    }
}

function previewTemplate() {
    // Client-side preview using sample data
    const sampleData = {
        customer_name: 'أحمد محمد',
        tracking_number: 'TRK-20260302-001',
        estimated_date: '2026-03-05',
        order_number: 'ORD-1234',
        company_name: 'أرامكس',
        delivery_attempts: '1',
    };
    const renderLocal = (tmpl) => {
        let result = tmpl;
        for (const [k, v] of Object.entries(sampleData)) {
            result = result.replaceAll(`{{${k}}}`, v);
        }
        return result;
    };
    const sms = renderLocal(document.getElementById('smsTemplate').value);
    const subject = renderLocal(document.getElementById('emailSubject').value);
    const body = renderLocal(document.getElementById('emailBody').value);
    const wa = renderLocal(document.getElementById('whatsappTemplate').value);

    document.getElementById('previewContent').innerHTML = `
        <div class="mb-3">
            <h6><i class="fa-solid fa-comment-sms me-1 text-success"></i>SMS</h6>
            <div class="bg-light rounded p-3" dir="rtl">${sms || '<span class="text-muted">فارغ</span>'}</div>
        </div>
        <div class="mb-3">
            <h6><i class="fa-solid fa-envelope me-1 text-primary"></i>Email</h6>
            <div class="bg-light rounded p-2 mb-1"><strong>Subject:</strong> ${subject || ''}</div>
            <div class="bg-light rounded p-3" dir="rtl">${body || '<span class="text-muted">فارغ</span>'}</div>
        </div>
        <div class="mb-3">
            <h6><i class="fa-brands fa-whatsapp me-1 text-success"></i>WhatsApp</h6>
            <div class="bg-light rounded p-3" dir="rtl">${wa || '<span class="text-muted">فارغ</span>'}</div>
        </div>
    `;
    new bootstrap.Modal(document.getElementById('previewModal')).show();
}
