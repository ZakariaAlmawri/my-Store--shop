/**
 * Shipping Companies Management — Client-Side Logic
 *
 * Handles: data fetching, table rendering, search/filter/sort,
 * two-phase add/edit slide-over, optimistic toggles, API keys panel,
 * test-connection, pagination, auto-save drafts.
 */

(function () {
    'use strict';

    /* ── State ────────────────────────────────────────────────────────── */
    const state = {
        companies: [],
        total: 0,
        page: 1,
        perPage: 15,
        totalPages: 0,
        search: '',
        filterStatus: '',
        filterType: '',
        sortBy: 'id',
        sortDir: 'desc',
        loading: true,
        editingId: null,       // null = add mode, number = edit mode
        formStep: 1,           // 1 or 2
        testResult: null,      // { success, message }
        draftTimer: null,
        countryCoverage: [],   // selected countries for the form
    };

    /* Country options used in multi-select */
    const COUNTRIES = [
        { code: 'SA', name: 'السعودية', flag: '🇸🇦' },
        { code: 'AE', name: 'الإمارات', flag: '🇦🇪' },
        { code: 'KW', name: 'الكويت', flag: '🇰🇼' },
        { code: 'BH', name: 'البحرين', flag: '🇧🇭' },
        { code: 'OM', name: 'عمان', flag: '🇴🇲' },
        { code: 'QA', name: 'قطر', flag: '🇶🇦' },
        { code: 'EG', name: 'مصر', flag: '🇪🇬' },
        { code: 'JO', name: 'الأردن', flag: '🇯🇴' },
        { code: 'IQ', name: 'العراق', flag: '🇮🇶' },
        { code: 'LB', name: 'لبنان', flag: '🇱🇧' },
        { code: 'US', name: 'أمريكا', flag: '🇺🇸' },
        { code: 'GB', name: 'بريطانيا', flag: '🇬🇧' },
        { code: 'DE', name: 'ألمانيا', flag: '🇩🇪' },
        { code: 'TR', name: 'تركيا', flag: '🇹🇷' },
        { code: 'IN', name: 'الهند', flag: '🇮🇳' },
        { code: 'CN', name: 'الصين', flag: '🇨🇳' },
    ];

    /* ── Initialisation ───────────────────────────────────────────────── */
    document.addEventListener('DOMContentLoaded', init);

    function init() {
        bindToolbar();
        bindSlideOver();
        fetchCompanies();
    }

    /* ── Data Fetching ────────────────────────────────────────────────── */
    async function fetchCompanies() {
        state.loading = true;
        renderTable();

        const params = new URLSearchParams({
            page: state.page,
            per_page: state.perPage,
            search: state.search,
            status: state.filterStatus,
            type: state.filterType,
            sort_by: state.sortBy,
            sort_dir: state.sortDir,
        });

        try {
            const res = await fetch(`/api/shipping-companies?${params}`);
            if (!res.ok) throw new Error('Fetch failed');
            const data = await res.json();
            state.companies = data.companies || [];
            state.total = data.total || 0;
            state.totalPages = data.total_pages || 0;
        } catch (err) {
            state.companies = [];
            notifier.showToast('فشل تحميل البيانات', 'error');
        }

        state.loading = false;
        renderTable();
        renderPagination();
    }

    /* ── Table Rendering ──────────────────────────────────────────────── */
    function renderTable() {
        const tbody = document.getElementById('sc-tbody');
        if (!tbody) return;

        if (state.loading) {
            tbody.innerHTML = Array.from({ length: 5 }, () => `
                <tr class="sc-skeleton-row">
                    <td><div class="sc-skeleton w-40"></div></td>
                    <td><div class="sc-skeleton w-120"></div></td>
                    <td><div class="sc-skeleton w-80"></div></td>
                    <td><div class="sc-skeleton w-60"></div></td>
                    <td><div class="sc-skeleton w-80"></div></td>
                    <td><div class="sc-skeleton w-60"></div></td>
                    <td><div class="sc-skeleton w-80"></div></td>
                </tr>
            `).join('');
            return;
        }

        if (state.companies.length === 0) {
            document.getElementById('sc-table-container').innerHTML = `
                <div class="sc-empty">
                    <div class="sc-empty-icon"><i class="fa-solid fa-truck-fast"></i></div>
                    <h4>لا توجد شركات شحن</h4>
                    <p>لم يتم إضافة أي شركات شحن بعد. ابدأ بإضافة أول شركة.</p>
                    <button class="sc-btn-add" onclick="window.scOpenAdd()">
                        <i class="fa-solid fa-plus"></i> إضافة شركة شحن
                    </button>
                </div>
            `;
            document.getElementById('sc-pagination').innerHTML = '';
            return;
        }

        // Make sure table structure exists
        const tableContainer = document.getElementById('sc-table-container');
        if (!tableContainer.querySelector('.sc-table')) {
            tableContainer.innerHTML = `
                <div class="sc-table-wrap">
                    <table class="sc-table">
                        <thead>
                            <tr>
                                <th>الشركة</th>
                                <th>التغطية</th>
                                <th>نوع الربط</th>
                                <th>رقم العقد</th>
                                <th>انتهاء العقد</th>
                                <th>الحالة</th>
                                <th>الإجراءات</th>
                            </tr>
                        </thead>
                        <tbody id="sc-tbody"></tbody>
                    </table>
                </div>
            `;
        }
        const tb = document.getElementById('sc-tbody');

        tb.innerHTML = state.companies.map(c => {
            const initials = c.name.substring(0, 2).toUpperCase();
            const countries = (c.country_coverage || []).slice(0, 3);
            const moreCount = (c.country_coverage || []).length - 3;
            const typeBadge = c.integration_type === 'api'
                ? '<span class="sc-badge sc-badge-blue"><i class="fa-solid fa-link"></i> API</span>'
                : '<span class="sc-badge sc-badge-purple"><i class="fa-solid fa-clipboard-list"></i> يدوي</span>';

            const expiryHtml = getExpiryBadge(c.contract_end_date);

            return `
            <tr data-id="${c.id}">
                <td>
                    <div class="sc-company-cell">
                        <div class="sc-avatar">
                            ${c.logo_url
                    ? `<img src="${escapeHtml(c.logo_url)}" alt="${escapeHtml(c.name)}">`
                    : escapeHtml(initials)}
                        </div>
                        <div>
                            <div style="font-weight:600;color:#1F2937">${escapeHtml(c.name)}</div>
                            <div style="font-size:.78rem;color:#9CA3AF">${escapeHtml(c.slug || '')}</div>
                        </div>
                    </div>
                </td>
                <td>
                    ${countries.map(code => {
                        const country = COUNTRIES.find(cc => cc.code === code);
                        return `<span class="sc-country-badge">${country ? country.flag + ' ' + country.name : escapeHtml(code)}</span>`;
                    }).join('')}
                    ${moreCount > 0 ? `<span class="sc-country-badge">+${moreCount}</span>` : ''}
                </td>
                <td>${typeBadge}</td>
                <td style="font-family:monospace;font-size:.8rem;color:#374151">${escapeHtml(c.contract_number || '—')}</td>
                <td>${expiryHtml}</td>
                <td>
                    <label class="sc-toggle" title="${c.is_active ? 'مفعّل' : 'معطّل'}">
                        <input type="checkbox" ${c.is_active ? 'checked' : ''}
                            onchange="window.scToggle(${c.id}, this)">
                        <span class="sc-toggle-slider"></span>
                    </label>
                </td>
                <td>
                    <div class="sc-actions">
                        <button class="sc-action-btn" title="تعديل" onclick="window.scEdit(${c.id})">
                            <i class="fa-solid fa-pen-to-square"></i>
                        </button>
                        ${c.integration_type === 'api' ? `
                        <button class="sc-action-btn" title="مفاتيح API" onclick="window.scShowKeys(${c.id})">
                            <i class="fa-solid fa-key"></i>
                        </button>` : ''}
                        <button class="sc-action-btn danger" title="حذف" onclick="window.scDelete(${c.id}, '${escapeHtml(c.name)}')">
                            <i class="fa-solid fa-trash"></i>
                        </button>
                    </div>
                </td>
            </tr>`;
        }).join('');
    }

    function getExpiryBadge(dateStr) {
        if (!dateStr) return '<span style="color:#9CA3AF">—</span>';
        const endDate = new Date(dateStr);
        const today = new Date();
        today.setHours(0, 0, 0, 0);
        const daysLeft = Math.ceil((endDate - today) / 86400000);
        const formatted = endDate.toLocaleDateString('ar-SA', { year: 'numeric', month: 'short', day: 'numeric' });

        if (daysLeft < 0) {
            return `<span class="sc-badge sc-badge-red"><i class="fa-solid fa-circle-exclamation"></i> منتهي</span>
                    <div style="font-size:.75rem;color:#9CA3AF;margin-top:2px">${formatted}</div>`;
        }
        if (daysLeft <= 30) {
            return `<span class="sc-badge sc-badge-amber"><i class="fa-solid fa-triangle-exclamation"></i> ${daysLeft} يوم</span>
                    <div style="font-size:.75rem;color:#9CA3AF;margin-top:2px">${formatted}</div>`;
        }
        return `<span style="font-size:.85rem;color:#374151">${formatted}</span>`;
    }

    /* ── Pagination ───────────────────────────────────────────────────── */
    function renderPagination() {
        const el = document.getElementById('sc-pagination');
        if (!el || state.totalPages <= 1) {
            if (el) el.innerHTML = '';
            return;
        }

        const from = (state.page - 1) * state.perPage + 1;
        const to = Math.min(state.page * state.perPage, state.total);

        let btns = '';
        btns += `<button class="sc-page-btn" ${state.page <= 1 ? 'disabled' : ''} onclick="window.scPage(${state.page - 1})"><i class="fa-solid fa-chevron-right"></i></button>`;
        for (let i = 1; i <= state.totalPages; i++) {
            if (state.totalPages > 7 && Math.abs(i - state.page) > 2 && i !== 1 && i !== state.totalPages) {
                if (i === state.page - 3 || i === state.page + 3)
                    btns += `<span style="padding:0 6px;color:#9CA3AF">…</span>`;
                continue;
            }
            btns += `<button class="sc-page-btn ${i === state.page ? 'active' : ''}" onclick="window.scPage(${i})">${i}</button>`;
        }
        btns += `<button class="sc-page-btn" ${state.page >= state.totalPages ? 'disabled' : ''} onclick="window.scPage(${state.page + 1})"><i class="fa-solid fa-chevron-left"></i></button>`;

        el.innerHTML = `
            <span class="sc-pagination-info">عرض ${from}–${to} من ${state.total}</span>
            <div class="sc-pagination-btns">${btns}</div>
        `;
    }

    /* ── Toolbar Bindings ─────────────────────────────────────────────── */
    function bindToolbar() {
        const searchInput = document.getElementById('sc-search');
        if (searchInput) {
            let timer;
            searchInput.addEventListener('input', () => {
                clearTimeout(timer);
                timer = setTimeout(() => {
                    state.search = searchInput.value.trim();
                    state.page = 1;
                    fetchCompanies();
                }, 350);
            });
        }

        const filterSelect = document.getElementById('sc-filter');
        if (filterSelect) {
            filterSelect.addEventListener('change', () => {
                const val = filterSelect.value;
                state.filterStatus = '';
                state.filterType = '';
                if (val === 'active' || val === 'inactive') state.filterStatus = val;
                if (val === 'api' || val === 'manual') state.filterType = val;
                state.page = 1;
                fetchCompanies();
            });
        }

        const sortSelect = document.getElementById('sc-sort');
        if (sortSelect) {
            sortSelect.addEventListener('change', () => {
                const [by, dir] = sortSelect.value.split('-');
                state.sortBy = by;
                state.sortDir = dir || 'desc';
                state.page = 1;
                fetchCompanies();
            });
        }
    }

    /* ── Slide-Over Panel ─────────────────────────────────────────────── */
    function bindSlideOver() {
        const overlay = document.getElementById('sc-overlay');
        if (overlay) overlay.addEventListener('click', closeSlideOver);
    }

    function openSlideOver(editId) {
        state.editingId = editId || null;
        state.formStep = 1;
        state.testResult = null;
        state.countryCoverage = [];
        clearFormErrors();

        const titleEl = document.getElementById('sc-slideover-title');
        titleEl.textContent = editId ? 'تعديل شركة الشحن' : 'إضافة شركة شحن جديدة';

        // Reset form
        const form = document.getElementById('sc-company-form');
        if (form) form.reset();

        // Reset integration type visuals
        document.querySelectorAll('.sc-radio-card').forEach(c => c.classList.remove('selected'));
        const manualCard = document.querySelector('[data-type="manual"]');
        if (manualCard) manualCard.classList.add('selected');

        // If editing, fetch and pre-fill
        if (editId) {
            prefillForm(editId);
        } else {
            // Try restore draft
            restoreDraft();
        }

        updateStepUI();
        showPhase(1);

        document.getElementById('sc-overlay').classList.add('active');
        document.getElementById('sc-slideover').classList.add('active');
        document.body.style.overflow = 'hidden';

        startDraftTimer();
    }

    function closeSlideOver() {
        document.getElementById('sc-overlay').classList.remove('active');
        document.getElementById('sc-slideover').classList.remove('active');
        document.body.style.overflow = '';
        stopDraftTimer();
    }

    async function prefillForm(id) {
        try {
            const res = await fetch(`/api/shipping-companies/${id}`);
            if (!res.ok) throw new Error();
            const { company: c } = await res.json();

            setVal('sc-name', c.name);
            setVal('sc-contract-number', c.contract_number);
            setVal('sc-contract-start', c.contract_start_date);
            setVal('sc-contract-end', c.contract_end_date);
            setVal('sc-notes', c.notes);
            setVal('sc-api-url', c.api_base_url);
            setVal('sc-account-number', c.account_number);
            setVal('sc-webhook-url', c.webhook_url);

            // Integration type
            const iType = c.integration_type || 'manual';
            document.querySelectorAll('.sc-radio-card').forEach(card => {
                card.classList.toggle('selected', card.dataset.type === iType);
            });
            document.getElementById('sc-integration-type').value = iType;
            togglePhase2Visibility(iType === 'api');

            // Countries
            state.countryCoverage = c.country_coverage || [];
            renderCountryTags();

            // Pre-fill masked secrets as placeholders
            if (c.api_key_masked) setVal('sc-api-key', '');
            if (c.api_secret_masked) setVal('sc-api-secret', '');
            if (c.webhook_secret_masked) setVal('sc-webhook-secret', '');

        } catch {
            notifier.showToast('فشل تحميل بيانات الشركة', 'error');
        }
    }

    /* ── Steps Navigation ─────────────────────────────────────────────── */
    function showPhase(step) {
        state.formStep = step;
        document.getElementById('sc-phase-1').style.display = step === 1 ? 'block' : 'none';
        document.getElementById('sc-phase-2').style.display = step === 2 ? 'block' : 'none';

        const iType = document.getElementById('sc-integration-type').value;

        // Footer buttons — adaptive per step
        const footerEl = document.getElementById('sc-slideover-footer');
        if (step === 1) {
            const isApi = iType === 'api';
            footerEl.innerHTML = `
                <button class="sc-btn sc-btn-secondary" onclick="window.scClosePanel()">
                    <i class="fa-solid fa-xmark"></i> إلغاء
                </button>
                <div class="sc-footer-end">
                    ${isApi
                    ? `<button class="sc-btn sc-btn-primary" onclick="window.scNextStep()">
                               التالي <i class="fa-solid fa-chevron-left"></i>
                           </button>`
                    : `<button class="sc-btn sc-btn-primary" onclick="window.scSubmitForm()">
                               <i class="fa-solid fa-check"></i> حفظ
                           </button>`
                }
                </div>
            `;
        } else {
            // Step 2 — API Settings: Back + Test Connection + Save
            footerEl.innerHTML = `
                <button class="sc-btn sc-btn-secondary" onclick="window.scPrevStep()">
                    <i class="fa-solid fa-chevron-right"></i> رجوع
                </button>
                <div class="sc-footer-end">
                    <button class="sc-btn sc-btn-test" onclick="window.scTestConnection()">
                        <i class="fa-solid fa-plug"></i> فحص الاتصال
                    </button>
                    <button class="sc-btn sc-btn-primary" onclick="window.scSubmitForm()">
                        <i class="fa-solid fa-check"></i> حفظ
                    </button>
                </div>
            `;
        }
        updateStepUI();
    }

    function updateStepUI() {
        const step1 = document.getElementById('sc-step-1');
        const step2 = document.getElementById('sc-step-2');
        if (!step1 || !step2) return;

        step1.className = 'sc-step' + (state.formStep === 1 ? ' active' : (state.formStep > 1 ? ' completed' : ''));
        step2.className = 'sc-step' + (state.formStep === 2 ? ' active' : '');

        const iType = document.getElementById('sc-integration-type').value;
        step2.style.opacity = iType === 'api' ? '1' : '.4';
    }

    function togglePhase2Visibility(show) {
        const phase2Section = document.getElementById('sc-phase-2');
        if (phase2Section) phase2Section.style.display = (show && state.formStep === 2) ? 'block' : 'none';
        showPhase(state.formStep);
    }

    /* ── Form Validation ──────────────────────────────────────────────── */
    function validatePhase1() {
        let valid = true;
        clearFormErrors();

        const name = getVal('sc-name');
        if (!name || name.length < 2) {
            showFieldError('sc-name', 'اسم الشركة مطلوب (حد أدنى حرفين)');
            valid = false;
        }

        if (state.countryCoverage.length === 0) {
            showFieldError('sc-country-input', 'يرجى اختيار دولة واحدة على الأقل');
            valid = false;
        }

        const contractNum = getVal('sc-contract-number');
        if (!contractNum) {
            showFieldError('sc-contract-number', 'رقم العقد مطلوب');
            valid = false;
        }

        const startDate = getVal('sc-contract-start');
        if (!startDate) {
            showFieldError('sc-contract-start', 'تاريخ بداية العقد مطلوب');
            valid = false;
        }

        const endDate = getVal('sc-contract-end');
        if (!endDate) {
            showFieldError('sc-contract-end', 'تاريخ نهاية العقد مطلوب');
            valid = false;
        }

        if (startDate && endDate && endDate <= startDate) {
            showFieldError('sc-contract-end', 'تاريخ النهاية يجب أن يكون بعد تاريخ البداية');
            valid = false;
        }

        const notes = getVal('sc-notes');
        if (notes && notes.length > 500) {
            showFieldError('sc-notes', 'الحد الأقصى 500 حرف');
            valid = false;
        }

        return valid;
    }

    function validatePhase2() {
        const iType = document.getElementById('sc-integration-type').value;
        if (iType !== 'api') return true;

        let valid = true;
        const url = getVal('sc-api-url');
        if (!url || !isValidUrl(url)) {
            showFieldError('sc-api-url', 'رابط API صالح مطلوب');
            valid = false;
        }

        // Only require secrets for new companies (not editing with masked existing)
        if (!state.editingId) {
            const apiKey = getVal('sc-api-key');
            if (!apiKey || apiKey.length < 16) {
                showFieldError('sc-api-key', 'مفتاح API مطلوب (16 حرف على الأقل)');
                valid = false;
            }
            const apiSecret = getVal('sc-api-secret');
            if (!apiSecret || apiSecret.length < 16) {
                showFieldError('sc-api-secret', 'كلمة سر API مطلوبة (16 حرف على الأقل)');
                valid = false;
            }
        }

        const accNum = getVal('sc-account-number');
        if (!accNum) {
            showFieldError('sc-account-number', 'رقم الحساب مطلوب');
            valid = false;
        }

        const webhookUrl = getVal('sc-webhook-url');
        if (!webhookUrl || !isValidUrl(webhookUrl)) {
            showFieldError('sc-webhook-url', 'رابط Webhook صالح مطلوب');
            valid = false;
        }

        if (!state.editingId) {
            const webhookSec = getVal('sc-webhook-secret');
            if (!webhookSec) {
                showFieldError('sc-webhook-secret', 'كلمة سر Webhook مطلوبة');
                valid = false;
            }
        }

        return valid;
    }

    function showFieldError(id, msg) {
        const el = document.getElementById(id);
        if (el) el.classList.add('error');
        const errEl = document.getElementById(id + '-error');
        if (errEl) { errEl.textContent = msg; errEl.classList.add('visible'); }
    }

    function clearFormErrors() {
        document.querySelectorAll('.sc-form-input.error').forEach(el => el.classList.remove('error'));
        document.querySelectorAll('.sc-form-error').forEach(el => { el.classList.remove('visible'); el.textContent = ''; });
    }

    function isValidUrl(str) {
        try { new URL(str); return true; } catch { return false; }
    }

    /* ── Form Submission ──────────────────────────────────────────────── */
    async function submitForm() {
        if (!validatePhase1()) { showPhase(1); return; }

        const iType = document.getElementById('sc-integration-type').value;
        if (iType === 'api' && !validatePhase2()) { showPhase(2); return; }

        const body = {
            name: getVal('sc-name'),
            country_coverage: state.countryCoverage,
            integration_type: iType,
            contract_number: getVal('sc-contract-number'),
            contract_start_date: getVal('sc-contract-start') || null,
            contract_end_date: getVal('sc-contract-end') || null,
            notes: getVal('sc-notes') || null,
        };

        if (iType === 'api') {
            body.api_base_url = getVal('sc-api-url');
            body.account_number = getVal('sc-account-number');
            body.webhook_url = getVal('sc-webhook-url');

            const apiKey = getVal('sc-api-key');
            const apiSecret = getVal('sc-api-secret');
            const webhookSecret = getVal('sc-webhook-secret');
            if (apiKey) body.api_key = apiKey;
            if (apiSecret) body.api_secret = apiSecret;
            if (webhookSecret) body.webhook_secret = webhookSecret;
        }

        const submitBtn = document.querySelector('#sc-slideover-footer .sc-btn-primary');
        if (submitBtn) { submitBtn.disabled = true; submitBtn.innerHTML = '<span class="spinner"></span> جاري الحفظ...'; }

        try {
            const url = state.editingId
                ? `/api/shipping-companies/${state.editingId}`
                : '/api/shipping-companies';
            const method = state.editingId ? 'PUT' : 'POST';

            const res = await fetch(url, {
                method,
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(body),
            });

            const data = await res.json();
            if (!res.ok) throw new Error(data.detail || 'Save failed');

            notifier.showToast(
                state.editingId ? 'تم تحديث الشركة بنجاح' : 'تم إضافة الشركة بنجاح',
                'success'
            );
            clearDraft();
            closeSlideOver();
            fetchCompanies();
        } catch (err) {
            notifier.showToast(err.message || 'فشل حفظ البيانات', 'error');
        } finally {
            if (submitBtn) { submitBtn.disabled = false; submitBtn.innerHTML = '<i class="fa-solid fa-check"></i> حفظ'; }
        }
    }

    /* ── Toggle Status ────────────────────────────────────────────────── */
    async function toggleStatus(id, checkbox) {
        // Optimistic UI — already toggled by the checkbox
        try {
            const res = await fetch(`/api/shipping-companies/${id}/toggle-status`, { method: 'PATCH' });
            const data = await res.json();
            if (!data.success) throw new Error();
            notifier.showToast(data.is_active ? 'تم تفعيل الشركة' : 'تم تعطيل الشركة', 'success');
        } catch {
            // Rollback
            checkbox.checked = !checkbox.checked;
            notifier.showToast('فشل تحديث الحالة', 'error');
        }
    }

    /* ── Delete ────────────────────────────────────────────────────────── */
    async function deleteCompany(id, name) {
        const confirmed = await notifier.showConfirm(`هل تريد حذف شركة "${name}"؟ لا يمكن التراجع عن هذا الإجراء.`);
        if (!confirmed) return;

        try {
            const res = await fetch(`/api/shipping-companies/${id}`, { method: 'DELETE' });
            const data = await res.json();
            if (!data.success) throw new Error();
            notifier.showToast('تم حذف الشركة بنجاح', 'success');
            fetchCompanies();
        } catch {
            notifier.showToast('فشل حذف الشركة', 'error');
        }
    }

    /* ── Test Connection ──────────────────────────────────────────────── */
    async function testConnection() {
        if (!state.editingId) {
            notifier.showToast('يرجى حفظ الشركة أولاً ثم اختبار الاتصال', 'warning');
            return;
        }

        const btn = document.getElementById('sc-test-btn');
        const resultEl = document.getElementById('sc-test-result');
        btn.classList.add('testing');
        btn.innerHTML = '<span class="spinner" style="border-color:rgba(55,65,81,.3);border-top-color:#374151"></span> جاري الاختبار...';
        resultEl.className = 'sc-test-result';
        resultEl.style.display = 'none';

        try {
            const res = await fetch(`/api/shipping-companies/${state.editingId}/test-connection`, { method: 'POST' });
            const data = await res.json();

            if (data.success) {
                resultEl.className = 'sc-test-result success';
                resultEl.innerHTML = `<i class="fa-solid fa-circle-check"></i> ${data.message}`;
            } else {
                resultEl.className = 'sc-test-result error';
                resultEl.innerHTML = `<i class="fa-solid fa-circle-xmark"></i> ${data.message}`;
            }
            resultEl.style.display = 'block';
        } catch {
            resultEl.className = 'sc-test-result error';
            resultEl.innerHTML = '<i class="fa-solid fa-circle-xmark"></i> فشل الاتصال';
            resultEl.style.display = 'block';
        } finally {
            btn.classList.remove('testing');
            btn.innerHTML = '<i class="fa-solid fa-plug"></i> اختبار الاتصال';
        }
    }

    /* ── API Keys Panel ───────────────────────────────────────────────── */
    async function showKeysPanel(id) {
        const company = state.companies.find(c => c.id === id);
        if (!company) return;

        const panel = document.getElementById('sc-keys-modal');
        const body = document.getElementById('sc-keys-body');
        document.getElementById('sc-keys-title').textContent = `مفاتيح API — ${company.name}`;

        body.innerHTML = `
            <div class="sc-keys-field">
                <div style="flex:1">
                    <label>API Key</label>
                    <div class="value" id="sc-kv-api-key">${escapeHtml(company.api_key_masked || '—')}</div>
                </div>
                <div class="sc-keys-actions">
                    <button class="sc-password-btn" title="نسخ" onclick="window.scCopyKey('sc-kv-api-key')"><i class="fa-solid fa-copy"></i></button>
                </div>
            </div>
            <div class="sc-keys-field">
                <div style="flex:1">
                    <label>API Secret</label>
                    <div class="value" id="sc-kv-api-secret">${escapeHtml(company.api_secret_masked || '—')}</div>
                </div>
                <div class="sc-keys-actions">
                    <button class="sc-password-btn" title="نسخ" onclick="window.scCopyKey('sc-kv-api-secret')"><i class="fa-solid fa-copy"></i></button>
                </div>
            </div>
            <div class="sc-keys-field">
                <div style="flex:1">
                    <label>Webhook Secret</label>
                    <div class="value" id="sc-kv-webhook-secret">${escapeHtml(company.webhook_secret_masked || '—')}</div>
                </div>
                <div class="sc-keys-actions">
                    <button class="sc-password-btn" title="نسخ" onclick="window.scCopyKey('sc-kv-webhook-secret')"><i class="fa-solid fa-copy"></i></button>
                </div>
            </div>
            <div class="sc-keys-field">
                <div style="flex:1">
                    <label>رقم الحساب</label>
                    <div class="value">${escapeHtml(company.account_number || '—')}</div>
                </div>
            </div>
            <div class="sc-keys-field">
                <div style="flex:1">
                    <label>عنوان API</label>
                    <div class="value">${escapeHtml(company.api_base_url || '—')}</div>
                </div>
            </div>
            <div class="sc-keys-field">
                <div style="flex:1">
                    <label>رابط Webhook</label>
                    <div class="value">${escapeHtml(company.webhook_url || '—')}</div>
                </div>
            </div>
            <div style="margin-top:20px;display:flex;gap:10px;flex-wrap:wrap">
                <button class="sc-btn sc-btn-outline" onclick="window.scRevealKeys(${id})">
                    <i class="fa-solid fa-eye"></i> كشف المفاتيح
                </button>
            </div>
        `;

        const bsModal = new bootstrap.Modal(panel);
        bsModal.show();
    }

    async function revealKeys(id) {
        try {
            const res = await fetch(`/api/shipping-companies/${id}/reveal-secrets`);
            if (!res.ok) throw new Error();
            const { company } = await res.json();

            const update = (elId, val) => {
                const el = document.getElementById(elId);
                if (el) el.textContent = val || '—';
            };
            update('sc-kv-api-key', company.api_key);
            update('sc-kv-api-secret', company.api_secret);
            update('sc-kv-webhook-secret', company.webhook_secret);
            notifier.showToast('تم كشف المفاتيح', 'info');
        } catch {
            notifier.showToast('فشل كشف المفاتيح', 'error');
        }
    }

    function copyKey(elId) {
        const el = document.getElementById(elId);
        if (!el) return;
        const text = el.textContent;
        if (!text || text === '—' || text.startsWith('****')) {
            notifier.showToast('اكشف المفتاح أولاً قبل النسخ', 'warning');
            return;
        }
        navigator.clipboard.writeText(text).then(() => {
            notifier.showToast('تم النسخ', 'success');
        });
    }

    /* ── Country Multi-Select ─────────────────────────────────────────── */
    function setupCountrySelect() {
        const input = document.getElementById('sc-country-input');
        const dropdown = document.getElementById('sc-country-dropdown');
        if (!input || !dropdown) return;

        input.addEventListener('focus', () => {
            renderCountryDropdown('');
            dropdown.classList.add('show');
        });
        input.addEventListener('input', () => {
            renderCountryDropdown(input.value.trim());
        });
        document.addEventListener('click', (e) => {
            if (!e.target.closest('.sc-multiselect')) {
                dropdown.classList.remove('show');
            }
        });
    }

    function renderCountryDropdown(filter) {
        const dropdown = document.getElementById('sc-country-dropdown');
        const filtered = COUNTRIES.filter(c =>
            !state.countryCoverage.includes(c.code) &&
            (c.name.includes(filter) || c.code.toLowerCase().includes(filter.toLowerCase()))
        );
        dropdown.innerHTML = filtered.map(c => `
            <div class="sc-multiselect-option" onclick="window.scAddCountry('${c.code}')">
                <span>${c.flag}</span> ${c.name}
            </div>
        `).join('') || '<div style="padding:12px;color:#9CA3AF;text-align:center">لا توجد نتائج</div>';
    }

    function addCountry(code) {
        if (!state.countryCoverage.includes(code)) {
            state.countryCoverage.push(code);
            renderCountryTags();
        }
        const input = document.getElementById('sc-country-input');
        if (input) { input.value = ''; input.focus(); }
        renderCountryDropdown('');
    }

    function removeCountry(code) {
        state.countryCoverage = state.countryCoverage.filter(c => c !== code);
        renderCountryTags();
    }

    function renderCountryTags() {
        const container = document.getElementById('sc-country-tags');
        if (!container) return;
        const existing = container.querySelectorAll('.tag');
        existing.forEach(t => t.remove());

        const input = container.querySelector('input');
        state.countryCoverage.forEach(code => {
            const c = COUNTRIES.find(cc => cc.code === code);
            const tag = document.createElement('span');
            tag.className = 'tag';
            tag.innerHTML = `${c ? c.flag + ' ' + c.name : code} <button onclick="window.scRemoveCountry('${code}')">&times;</button>`;
            container.insertBefore(tag, input);
        });
    }

    /* ── Integration Type Toggle ──────────────────────────────────────── */
    function selectIntegrationType(type) {
        document.getElementById('sc-integration-type').value = type;
        document.querySelectorAll('.sc-radio-card').forEach(c => {
            c.classList.toggle('selected', c.dataset.type === type);
        });
        togglePhase2Visibility(type === 'api');
    }

    /* ── Password Toggle ──────────────────────────────────────────────── */
    function togglePasswordVisibility(inputId) {
        const input = document.getElementById(inputId);
        if (!input) return;
        input.type = input.type === 'password' ? 'text' : 'password';
    }

    function copyField(inputId) {
        const input = document.getElementById(inputId);
        if (!input || !input.value) return;
        navigator.clipboard.writeText(input.value).then(() => {
            notifier.showToast('تم النسخ', 'success');
        });
    }

    /* ── Auto-Save Draft ──────────────────────────────────────────────── */
    function startDraftTimer() {
        stopDraftTimer();
        state.draftTimer = setInterval(saveDraft, 30000);
    }

    function stopDraftTimer() {
        if (state.draftTimer) clearInterval(state.draftTimer);
    }

    function saveDraft() {
        if (state.editingId) return; // only for new companies
        const draft = {
            name: getVal('sc-name'),
            contract_number: getVal('sc-contract-number'),
            contract_start: getVal('sc-contract-start'),
            contract_end: getVal('sc-contract-end'),
            notes: getVal('sc-notes'),
            integration_type: document.getElementById('sc-integration-type').value,
            countries: state.countryCoverage,
            api_url: getVal('sc-api-url'),
            account_number: getVal('sc-account-number'),
            webhook_url: getVal('sc-webhook-url'),
        };
        localStorage.setItem('sc_draft', JSON.stringify(draft));
    }

    function restoreDraft() {
        try {
            const raw = localStorage.getItem('sc_draft');
            if (!raw) return;
            const d = JSON.parse(raw);
            setVal('sc-name', d.name);
            setVal('sc-contract-number', d.contract_number);
            setVal('sc-contract-start', d.contract_start);
            setVal('sc-contract-end', d.contract_end);
            setVal('sc-notes', d.notes);
            setVal('sc-api-url', d.api_url);
            setVal('sc-account-number', d.account_number);
            setVal('sc-webhook-url', d.webhook_url);
            if (d.integration_type) selectIntegrationType(d.integration_type);
            if (d.countries) { state.countryCoverage = d.countries; renderCountryTags(); }
        } catch { /* ignore */ }
    }

    function clearDraft() {
        localStorage.removeItem('sc_draft');
    }

    /* ── Utilities ─────────────────────────────────────────────────────── */
    function getVal(id) { const el = document.getElementById(id); return el ? el.value.trim() : ''; }
    function setVal(id, val) { const el = document.getElementById(id); if (el) el.value = val || ''; }

    function escapeHtml(str) {
        if (!str) return '';
        const div = document.createElement('div');
        div.textContent = str;
        return div.innerHTML;
    }

    /* ── Expose to Window ─────────────────────────────────────────────── */
    window.scOpenAdd = () => openSlideOver(null);
    window.scEdit = (id) => openSlideOver(id);
    window.scClosePanel = closeSlideOver;
    window.scNextStep = () => { if (validatePhase1()) showPhase(2); };
    window.scPrevStep = () => showPhase(1);
    window.scSubmitForm = submitForm;
    window.scToggle = toggleStatus;
    window.scDelete = deleteCompany;
    window.scTestConnection = testConnection;
    window.scShowKeys = showKeysPanel;
    window.scRevealKeys = revealKeys;
    window.scCopyKey = copyKey;
    window.scPage = (p) => { state.page = p; fetchCompanies(); };
    window.scAddCountry = addCountry;
    window.scRemoveCountry = removeCountry;
    window.scSelectType = selectIntegrationType;
    window.scTogglePwd = togglePasswordVisibility;
    window.scCopyField = copyField;

    // Init country select after DOM
    document.addEventListener('DOMContentLoaded', setupCountrySelect);
})();
