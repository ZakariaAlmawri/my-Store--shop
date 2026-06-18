/**
 * Order Management Logic
 */

const API_BASE = '/api';



// --- ORDERS MANAGER (List & Table) ---
const OrdersManager = {
    state: {
        page: 1,
        limit: 10,
        filters: {}
    },

    init() {
        this.loadOrders();
        // Debounce search
        const searchInput = document.getElementById('searchInput');
        let timeout = null;
        searchInput.addEventListener('input', (e) => {
            clearTimeout(timeout);
            timeout = setTimeout(() => {
                this.loadOrders({ search: e.target.value, page: 1 });
            }, 500);
        });

        // Close dropdowns when clicking outside
        document.addEventListener('click', (e) => {
            if (!e.target.closest('.action-dropdown')) {
                document.querySelectorAll('.dropdown-menu').forEach(el => el.classList.remove('show'));
            }
        });
    },

    async loadOrders(overrides = {}) {
        const status = document.getElementById('statusFilter').value;
        const dateFrom = document.getElementById('dateFrom').value;
        const dateTo = document.getElementById('dateTo').value;
        const search = document.getElementById('searchInput').value;

        this.state = { ...this.state, ...overrides };
        if (overrides.page) this.state.page = overrides.page;

        const tbody = document.getElementById('ordersTableBody');
        tbody.innerHTML = '<tr><td colspan="8" style="text-align:center; padding:20px">جاري التحميل...</td></tr>';

        try {
            const params = new URLSearchParams({
                page: this.state.page,
                limit: this.state.limit,
                status: status !== 'all' ? status : '',
                search: search,
                date_from: dateFrom,
                date_to: dateTo
            });

            // Clean empty params
            for (const [key, value] of [...params.entries()]) {
                if (!value) params.delete(key);
            }

            const res = await axios.get(`${API_BASE}/orders_list?${params.toString()}`, {
                headers: { 'Authorization': `Bearer ${localStorage.getItem('access_token')}` }
            });

            this.renderTable(res.data.data);
            this.renderPagination(res.data.meta);

        } catch (e) {
            console.error(e);
            tbody.innerHTML = '<tr><td colspan="8" style="text-align:center; color:red">حدث خطأ في جلب البيانات</td></tr>';
        }
    },

    renderTable(orders) {
        const tbody = document.getElementById('ordersTableBody');
        if (!orders.length) {
            tbody.innerHTML = '<tr><td colspan="9" style="text-align:center; padding:20px">لا توجد طلبات مطابقة</td></tr>';
            return;
        }

        const statusMap = {
            'new': { text: 'جديد', class: 'info' },
            'processing': { text: 'جاري التجهيز', class: 'warning' },
            'ready': { text: 'جاهز', class: 'primary' },
            'shipping': { text: 'جاري التوصيل', class: 'warning' },
            'completed': { text: 'مكتمل', class: 'success' },
            'cancelled': { text: 'ملغي', class: 'danger' }
        };

        tbody.innerHTML = orders.map(o => `
            <tr>
                <td>
                    <input type="checkbox" class="order-checkbox" value="${o.id}" 
                        onchange="OrdersManager.toggleSelectRow(${o.id})"
                        ${this.state.selectedIds?.includes(o.id) ? 'checked' : ''}>
                </td>
                <td>#${o.id}</td>
                <td>
                    <div style="font-weight:bold">${o.customer}</div>
                    <div style="font-size:0.8rem; color:#94a3b8">${o.customer_phone || ''}</div>
                </td>
                <td>${o.date}</td>
                <td><span class="status-badge ${statusMap[o.status]?.class || 'default'}">${statusMap[o.status]?.text || o.status}</span></td>
                <td>${o.payment_method}</td>
                <td>${o.items_count}</td>
                <td style="font-weight:bold">${o.total.toFixed(2)}</td>
                <td>
                    <div class="action-dropdown">
                        <button class="action-dropdown-btn" onclick="OrdersManager.toggleDropdown(event, ${o.id})">
                            <i class="fa-solid fa-ellipsis-vertical"></i>
                        </button>
                        <div id="dropdown-${o.id}" class="dropdown-menu">
                            <a href="/orders/${o.id}" class="dropdown-item">
                                <i class="fa-solid fa-eye"></i> عرض التفاصيل
                            </a>
                            <a href="javascript:void(0)" onclick="OrdersManager.printInvoice(${o.id})" class="dropdown-item">
                                <i class="fa-solid fa-print"></i> طباعة الفاتورة
                            </a>
                            <a href="javascript:void(0)" onclick="OrdersManager.whatsappCustomer('${o.customer_phone}')" class="dropdown-item">
                                <i class="fa-brands fa-whatsapp"></i> مراسلة العميل
                            </a>
                        </div>
                    </div>
                </td>
            </tr>
        `).join('');

        this.updateBulkToolbar();
    },

    toggleSelectAll() {
        const checkboxes = document.querySelectorAll('.order-checkbox');
        const mainCb = document.getElementById('selectAll');
        const ids = [];

        checkboxes.forEach(cb => {
            cb.checked = mainCb.checked;
            if (cb.checked) ids.push(parseInt(cb.value));
        });

        this.state.selectedIds = mainCb.checked ? ids : [];
        this.updateBulkToolbar();
    },

    toggleSelectRow(id) {
        if (!this.state.selectedIds) this.state.selectedIds = [];
        const index = this.state.selectedIds.indexOf(id);
        if (index > -1) {
            this.state.selectedIds.splice(index, 1);
        } else {
            this.state.selectedIds.push(id);
        }
        this.updateBulkToolbar();

        // Update Select All Checkbox State
        const allChecked = document.querySelectorAll('.order-checkbox:not(:checked)').length === 0;
        document.getElementById('selectAll').checked = allChecked && this.state.selectedIds.length > 0;
    },

    updateBulkToolbar() {
        if (!this.state.selectedIds) this.state.selectedIds = [];
        const count = this.state.selectedIds.length;

        const countElement = document.getElementById('selectedCount');
        if (countElement) {
            countElement.innerText = count;
        }

        const toolbar = document.getElementById('bulkToolbar');
        if (toolbar) {
            if (count > 0) toolbar.classList.add('show');
            else toolbar.classList.remove('show');
        }
    },

    async executeBulkAction(action) {
        if (!this.state.selectedIds || this.state.selectedIds.length === 0) return;

        if (action === 'delete') {
            if (!confirm(`هل أنت متأكد من حذف ${this.state.selectedIds.length} طلب؟ هذا الإجراء لا يمكن التراجع عنه.`)) return;

            try {
                await axios.post(`${API_BASE}/orders/bulk/delete`, { ids: this.state.selectedIds }, {
                    headers: { 'Authorization': `Bearer ${localStorage.getItem('access_token')}` }
                });
                Toast.show('نجاح', 'تم الحذف بنجاح', 'success');
                this.state.selectedIds = [];
                this.loadOrders();
            } catch (e) {
                Toast.show('خطأ', 'فشل الحذف: ' + (e.response?.data?.detail || e.message), 'error');
            }
        } else if (action === 'status') {
            const status = document.getElementById('bulkStatusSelect').value;
            if (!status) {
                Toast.show('تنبيه', 'يرجى اختيار حالة', 'warning');
                return;
            }

            try {
                await axios.post(`${API_BASE}/orders/bulk/status`,
                    { ids: this.state.selectedIds, value: status },
                    { headers: { 'Authorization': `Bearer ${localStorage.getItem('access_token')}` } }
                );
                Toast.show('نجاح', 'تم تحديث الحالة بنجاح', 'success');
                this.state.selectedIds = [];
                document.getElementById('bulkStatusSelect').value = ''; // Reset select
                this.loadOrders();
            } catch (e) {
                Toast.show('خطأ', 'فشل التحديث: ' + (e.response?.data?.detail || e.message), 'error');
            }
        }
    },

    toggleDropdown(event, id) {
        event.stopPropagation();
        // Close others
        document.querySelectorAll('.dropdown-menu').forEach(el => {
            if (el.id !== `dropdown-${id}`) el.classList.remove('show');
        });
        const menu = document.getElementById(`dropdown-${id}`);
        if (menu) menu.classList.toggle('show');
    },

    printInvoice(id) {
        // In real app, open specific invoice URL
        window.open(`/orders/${id}?print=true`, '_blank');
    },

    whatsappCustomer(phone) {
        if (!phone) {
            Toast.show('تنبيه', 'لا يوجد رقم هاتف للعميل', 'warning');
            return;
        }
        // Basic cleaning
        let p = phone.replace(/[^\d]/g, '');
        if (p.startsWith('05')) p = '966' + p.substring(1); // SA logic example
        window.open(`https://wa.me/${p}`, '_blank');
    },

    renderPagination(meta) {
        const container = document.getElementById('pagination');
        let html = '';

        // Prev
        if (meta.page > 1) {
            html += `<button class="page-btn" onclick="OrdersManager.loadOrders({page:${meta.page - 1}})"><i class="fa fa-chevron-right"></i></button>`;
        }

        // Numbers (Simplified)
        for (let i = 1; i <= meta.pages; i++) {
            // Show first, last, and around current
            if (i === 1 || i === meta.pages || (i >= meta.page - 1 && i <= meta.page + 1)) {
                html += `<button class="page-btn ${i === meta.page ? 'active' : ''}" onclick="OrdersManager.loadOrders({page:${i}})">${i}</button>`;
            } else if (i === meta.page - 2 || i === meta.page + 2) {
                html += `<span>...</span>`;
            }
        }

        // Next
        if (meta.page < meta.pages) {
            html += `<button class="page-btn" onclick="OrdersManager.loadOrders({page:${meta.page + 1}})"><i class="fa fa-chevron-left"></i></button>`;
        }

        container.innerHTML = html;
    }
};

// --- WIZARD LOGIC (Create Order) ---
const Wizard = {
    cart: [],
    customerId: null,
    step: 1,
    shippingCompanies: [],
    selectedShippingId: null,

    reset() {
        this.cart = [];
        this.customerId = null;
        this.step = 1;
        this.selectedShippingId = null;
        this.updateUI();
        this.renderCart();

        // Product Search Listener
        const searchInput = document.getElementById('productSearch');
        searchInput.value = '';
        searchInput.oninput = (e) => this.searchProducts(e.target.value);

        // Customer Search Listener  
        this.initCustomerSearch();

        // Load currencies for Step 1
        this.loadCurrencies();

        // Load shipping companies for Step 3
        this.loadShippingCompanies();
    },

    /** Initialize dynamic customer search with dropdown */
    initCustomerSearch() {
        const input = document.getElementById('customerSearch');
        const results = document.getElementById('customerSearchResults');
        if (!input || !results) return;

        input.value = '';
        let timeout = null;

        input.oninput = (e) => {
            clearTimeout(timeout);
            const q = e.target.value.trim();
            if (q.length < 2) {
                results.style.display = 'none';
                return;
            }
            timeout = setTimeout(() => this.searchCustomers(q), 300);
        };

        // Close dropdown when clicking outside
        document.addEventListener('click', (e) => {
            if (!e.target.closest('#customerSearch') && !e.target.closest('#customerSearchResults')) {
                results.style.display = 'none';
            }
        });
    },

    /** Load currencies from settings API and populate dropdown */
    async loadCurrencies() {
        const select = document.getElementById('orderCurrency');
        if (!select) return;

        try {
            const res = await fetch(`${API_BASE}/settings/currencies`);
            const currencies = await res.json();

            select.innerHTML = '';
            if (!currencies || currencies.length === 0) {
                select.innerHTML = '<option value="SAR">ريال سعودي (SAR)</option>';
                return;
            }

            currencies.forEach(c => {
                const opt = document.createElement('option');
                opt.value = c.code;
                opt.textContent = `${c.name_ar || c.name || c.code} (${c.code})`;
                if (c.is_default) opt.selected = true;
                select.appendChild(opt);
            });
        } catch (e) {
            console.error('Currency load error:', e);
            select.innerHTML = '<option value="SAR">ريال سعودي (SAR)</option>';
        }
    },

    /** Search customers via API and show dropdown */
    async searchCustomers(query) {
        const results = document.getElementById('customerSearchResults');
        results.innerHTML = '<div style="padding:10px;text-align:center;color:#94a3b8"><i class="fa fa-spinner fa-spin"></i> جاري البحث...</div>';
        results.style.display = 'block';

        try {
            const res = await fetch(`${API_BASE}/customers?search=${encodeURIComponent(query)}&limit=10`);
            const data = await res.json();
            const customers = data.customers || data.data || [];

            if (!customers.length) {
                results.innerHTML = '<div style="padding:10px;text-align:center;color:#94a3b8">لا توجد نتائج</div>';
                return;
            }

            results.innerHTML = customers.map(c => `
                <div class="search-item" style="padding:10px;cursor:pointer;border-bottom:1px solid #f1f5f9;display:flex;align-items:center;gap:10px" 
                     onclick="Wizard.selectCustomer(${c.id}, '${(c.name || '').replace(/'/g, "\\'")}', '${c.mobile || ''}', '${c.email || ''}')">
                    <div style="width:36px;height:36px;background:#e2e8f0;border-radius:50%;display:flex;align-items:center;justify-content:center;font-weight:bold;color:#64748b;flex-shrink:0">
                        ${(c.name || '?')[0]}
                    </div>
                    <div style="flex:1;min-width:0">
                        <div style="font-weight:600;font-size:0.9rem">${c.name || 'بدون اسم'}</div>
                        <div style="font-size:0.8rem;color:#94a3b8">${c.mobile || ''} ${c.email ? '• ' + c.email : ''}</div>
                    </div>
                    <div style="font-size:0.75rem;color:#10b981">${c.total_orders || 0} طلب</div>
                </div>
            `).join('');
        } catch (e) {
            console.error('Customer search error:', e);
            results.innerHTML = '<div style="padding:10px;text-align:center;color:#e74c3c">فشل البحث</div>';
        }
    },

    /** Select a customer from the dropdown */
    selectCustomer(id, name, mobile, email) {
        this.customerId = id;
        document.getElementById('customerSearch').value = name;
        document.getElementById('customerSearchResults').style.display = 'none';
        document.getElementById('guestName').value = name;
        document.getElementById('guestPhone').value = mobile;

        // Show selected customer badge
        const badge = document.getElementById('selectedCustomerBadge');
        if (badge) {
            badge.innerHTML = `
                <div class="alert alert-success py-2 px-3 d-flex align-items-center gap-2 mt-2" style="font-size:0.9rem">
                    <i class="fa-solid fa-circle-check"></i>
                    <span>تم اختيار: <strong>${name}</strong></span>
                    <button type="button" class="btn-close ms-auto" style="font-size:0.6rem" onclick="Wizard.clearCustomer()"></button>
                </div>`;
        }
    },

    /** Clear selected customer */
    clearCustomer() {
        this.customerId = null;
        document.getElementById('customerSearch').value = '';
        document.getElementById('guestName').value = '';
        document.getElementById('guestPhone').value = '';
        const badge = document.getElementById('selectedCustomerBadge');
        if (badge) badge.innerHTML = '';
    },

    /** Load real shipping companies from the database */
    async loadShippingCompanies() {
        try {
            const res = await fetch(`${API_BASE}/shipping-companies`, {
                headers: { 'Authorization': `Bearer ${localStorage.getItem('access_token')}` }
            });
            const data = await res.json();
            const companies = data.companies || data || [];
            this.shippingCompanies = companies.filter(c => c.is_active !== false);
            this.renderShippingOptions();
        } catch (e) {
            console.error('Shipping companies load error:', e);
        }
    },

    /** Render shipping companies as radio options in Step 3 */
    renderShippingOptions() {
        const container = document.getElementById('shippingOptionsContainer');
        if (!container) return;

        if (!this.shippingCompanies.length) {
            container.innerHTML = `
                <div class="p-3 bg-light border rounded mb-3">
                    <div class="form-check">
                        <input class="form-check-input" type="radio" name="shipping" value="standard" id="shipStandard" checked>
                        <label class="form-check-label" for="shipStandard">
                            شحن قياسي (يتم حسابه تلقائياً)
                        </label>
                    </div>
                </div>`;
            return;
        }

        container.innerHTML = this.shippingCompanies.map((c, i) => `
            <div class="p-3 bg-light border rounded mb-2" style="cursor:pointer" onclick="document.getElementById('ship_${c.id}').checked=true; Wizard.selectedShippingId=${c.id}">
                <div class="form-check">
                    <input class="form-check-input" type="radio" name="shipping" value="${c.id}" id="ship_${c.id}" ${i === 0 ? 'checked' : ''} onchange="Wizard.selectedShippingId=${c.id}">
                    <label class="form-check-label d-flex align-items-center gap-2" for="ship_${c.id}" style="cursor:pointer">
                        <i class="fa-solid fa-truck text-primary"></i>
                        <div>
                            <div class="fw-bold">${c.name}</div>
                            <small class="text-muted">${c.provider || 'شحن مخصص'} ${c.estimated_days ? '• ' + c.estimated_days + ' أيام عمل' : ''}</small>
                        </div>
                    </label>
                </div>
            </div>
        `).join('');

        // Auto-select first
        if (this.shippingCompanies.length > 0) {
            this.selectedShippingId = this.shippingCompanies[0].id;
        }
    },

    updateUI() {
        // Steps
        document.querySelectorAll('.wizard-step-panel').forEach((el, idx) => {
            el.classList.remove('active');
            if (idx + 1 === this.step) el.classList.add('active');
        });

        // Dots
        document.querySelectorAll('.step-dot').forEach((el, idx) => {
            el.classList.remove('active');
            if (idx + 1 <= this.step) el.classList.add('active');
        });

        // Buttons
        document.getElementById('prevBtn').style.display = this.step > 1 ? 'block' : 'none';
        const nextBtn = document.getElementById('nextBtn');
        if (this.step === 3) {
            nextBtn.innerText = 'تأكيد وإنشاء الطلب';
            nextBtn.onclick = () => this.submitOrder();
        } else {
            nextBtn.innerText = this.step === 1 ? 'التالي: العميل' : 'التالي: الدفع';
            nextBtn.onclick = () => this.nextStep();
        }
    },

    nextStep() {
        if (this.step === 1 && this.cart.length === 0) {
            window.notifier.showToast("يرجى إضافة منتجات أولاً", 'warning');
            return;
        }
        if (this.step === 2) {
            // Validate Customer
            // If manual guest entry
            const guestName = document.getElementById('guestName').value;
            if (!this.customerId && !guestName) {
                window.notifier.showToast("يرجى اختيار عميل أو إدخال اسم العميل", 'warning');
                return;
            }
        }

        if (this.step === 3) return; // Handled by submit

        this.step++;
        this.updateUI();
        if (this.step === 3) this.calculateTotals();
    },

    prevStep() {
        if (this.step > 1) {
            this.step--;
            this.updateUI();
        }
    },

    // --- Step 1: Products ---
    async searchProducts(query) {
        if (query.length < 2) {
            document.getElementById('searchResults').style.display = 'none';
            return;
        }

        const token = localStorage.getItem('access_token');
        const results = document.getElementById('searchResults');

        if (!token) {
            results.innerHTML = `
                <div style="padding:15px; text-align:center; color:#e74c3c; background:#fee;">
                    <i class="fa fa-lock"></i><br>
                    <strong>يرجى تسجيل الدخول أولاً لرؤية المنتجات</strong>
                </div>
            `;
            results.style.display = 'block';
            return;
        }

        try {
            // Show loading
            results.innerHTML = '<div style="padding:15px; text-align:center"><i class="fa fa-spinner fa-spin"></i> جاري البحث...</div>';
            results.style.display = 'block';

            const res = await axios.get(`${API_BASE}/pos/products?search=${query}`, {
                headers: { 'Authorization': `Bearer ${token}` }
            });

            if (res.data.length === 0) {
                results.innerHTML = '<div style="padding:15px; text-align:center; color:#94a3b8">لا توجد منتجات مطابقة</div>';
                return;
            }

            results.innerHTML = res.data.map(p => `
                <div class="search-item" onclick="Wizard.addToCart('${p.id}', '${p.name.replace(/'/g, "\\'")}', ${p.price})">
                    <img src="${p.image}" style="width:30px;height:30px;border-radius:4px;object-fit:cover" onerror="this.src='/static/placeholder.png'">
                    <div>
                        <div style="font-weight:bold;font-size:0.9rem">${p.name}</div>
                        <div style="color:#10b981;font-size:0.8rem">${p.price.toFixed(2)} SAR</div>
                    </div>
                </div>
            `).join('');
            results.style.display = 'block';
        } catch (e) {
            console.error('Search error:', e);

            if (e.response?.status === 401) {
                results.innerHTML = `
                    <div style="padding:15px; text-align:center; color:#e74c3c; background:#fee;">
                        <i class="fa fa-exclamation-triangle"></i><br>
                        <strong>انتهت صلاحية الجلسة</strong><br>
                        <small>جاري إعادة التوجيه لتسجيل الدخول...</small>
                    </div>
                `;
                setTimeout(() => window.location.href = '/login', 2000);
            } else if (e.response?.status === 404) {
                results.innerHTML = '<div style="padding:15px; text-align:center; color:#94a3b8">لا توجد منتجات مطابقة</div>';
            } else {
                results.innerHTML = `
                    <div style="padding:15px; text-align:center; color:#e74c3c">
                        <i class="fa fa-times-circle"></i> فشل تحميل المنتجات<br>
                        <small>${e.response?.data?.detail || 'حاول مرة أخرى'}</small>
                    </div>
                `;
            }
            results.style.display = 'block';
        }
    },

    addToCart(id, name, price) {
        // id is now a string (UUID)
        const existing = this.cart.find(i => i.variant_id === id);
        if (existing) {
            existing.quantity++;
        } else {
            this.cart.push({ variant_id: id, name, price, quantity: 1 });
        }
        document.getElementById('productSearch').value = '';
        document.getElementById('searchResults').style.display = 'none';
        this.renderCart();
    },

    updateQty(id, delta) {
        const item = this.cart.find(i => i.variant_id === id);
        if (!item) return;
        item.quantity += delta;
        if (item.quantity <= 0) {
            this.cart = this.cart.filter(i => i.variant_id !== id);
        }
        this.renderCart();
    },

    renderCart() {
        const tbody = document.getElementById('cartItemsBody');
        const emptyMsg = document.getElementById('emptyCartMsg');

        if (this.cart.length === 0) {
            tbody.innerHTML = '';
            emptyMsg.style.display = 'block';
            return;
        }

        emptyMsg.style.display = 'none';
        tbody.innerHTML = this.cart.map(item => `
            <tr>
                <td>${item.name}</td>
                <td>${item.price.toFixed(2)}</td>
                <td>
                    <div style="display:flex;align-items:center;gap:5px;justify-content:flex-end">
                        <button onclick="Wizard.updateQty('${item.variant_id}', -1)" style="padding:2px 6px">-</button>
                        <span>${item.quantity}</span>
                        <button onclick="Wizard.updateQty('${item.variant_id}', 1)" style="padding:2px 6px">+</button>
                    </div>
                </td>
                <td>${(item.price * item.quantity).toFixed(2)}</td>
                <td><i class="fa fa-trash" style="color:red;cursor:pointer" onclick="Wizard.updateQty('${item.variant_id}', -999)"></i></td>
            </tr>
        `).join('');
    },

    // --- Step 3: Check & Submit ---
    async calculateTotals() {
        try {
            const payload = { items: this.cart.map(i => ({ variant_id: i.variant_id, quantity: i.quantity })) };
            const res = await axios.post(`${API_BASE}/orders/calculate`, payload, {
                headers: { 'Authorization': `Bearer ${localStorage.getItem('access_token')}` }
            });

            const data = res.data;
            document.getElementById('summSubtotal').innerText = data.subtotal.toFixed(2);
            document.getElementById('summShipping').innerText = data.shipping.toFixed(2);
            document.getElementById('summTax').innerText = data.tax.toFixed(2);
            document.getElementById('summTotal').innerText = data.total.toFixed(2) + ' SAR';

            this.calculatedTotal = data.total; // Store for verification
        } catch (e) {
            console.error("Calculation Error", e);
        }
    },

    async submitOrder() {
        if (!await window.notifier.showConfirm("تأكيد إنشاء الطلب؟")) return;

        const guestName = document.getElementById('guestName').value;

        const payload = {
            customer_id: this.customerId || 0,
            items: this.cart.map(i => ({ variant_id: i.variant_id, quantity: i.quantity })),
            shipping_method: "standard",
            shipping_company: this.selectedShippingId || null
        };

        try {
            const res = await axios.post(`${API_BASE}/orders`, payload, {
                headers: { 'Authorization': `Bearer ${localStorage.getItem('access_token')}` }
            });
            window.notifier.showFlashToast("تم إنشاء الطلب بنجاح!", 'success');
            window.location.href = `/orders/${res.data.id}`;
        } catch (e) {
            window.notifier.showToast("فشل إنشاء الطلب: " + (e.response?.data?.detail || e.message), 'error');
        }
    }
};
