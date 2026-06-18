/**
 * Create Order Wizard Logic
 */

const API_BASE = '/api';

window.Wizard = {
    step: 1,
    cart: [],

    // Loaded Data
    warehouses: [],
    currencies: [],
    countries: [],
    paymentMethods: [],

    // State
    customerMode: 'existing', // 'existing' | 'guest'
    selectedCustomer: null,
    customerAddresses: [],
    selectedAddressId: null,

    shippingOptions: [],
    selectedShippingId: null,
    selectedPaymentMethod: null,

    totals: {
        subtotal: 0,
        shipping: 0,
        tax: 0,
        total: 0
    },

    modalProducts: [],

    async init() {
        this.setupEventListeners();
        await this.loadInitialData();
        this.updateCartUI();
        this.updateStepperUI();
    },

    setupEventListeners() {
        // Customer search debounce
        const searchInput = document.getElementById('customerSearch');
        if (searchInput) {
            let timeout;
            searchInput.addEventListener('input', (e) => {
                clearTimeout(timeout);
                timeout = setTimeout(() => this.searchCustomer(e.target.value), 400);
            });

            // Hide results on outside click
            document.addEventListener('click', (e) => {
                if (!e.target.closest('#customerSearch') && !e.target.closest('#customerSearchResults')) {
                    document.getElementById('customerSearchResults').style.display = 'none';
                }
            });
        }
    },

    async loadInitialData() {
        try {
            const [whRes, curRes, countRes, payRes] = await Promise.all([
                axios.get(`${API_BASE}/warehouses`),
                axios.get(`${API_BASE}/settings/currencies`),
                axios.get('/api/logistics/shipping-zones/countries'),
                axios.get(`${API_BASE}/settings/payment`)
            ]);

            this.warehouses = whRes.data;
            this.currencies = curRes.data;
            this.countries = countRes.data.countries || countRes.data;
            this.paymentMethods = payRes.data;

            this.populateSelect('warehouseSelect', this.warehouses, 'id', 'name', 'اختر المستودع...');

            // Populate currency dropdown and show it
            this.populateCurrencySelect();

            // Populate guest and modal country dropdowns
            this.populateSelect('guestCountry', this.countries, 'code', 'name_ar', 'اختر الدولة...');
            this.populateSelect('modalCountry', this.countries, 'code', 'name_ar', 'اختر الدولة...');

            this.renderPaymentMethods();

        } catch (error) {
            console.error('Failed to load initial data', error);
            if (window.notifier) window.notifier.showToast('فشل في تحميل الإعدادات الأساسية. يرجى تحديث الصفحة.', 'danger');
        }
    },

    populateCurrencySelect() {
        const el = document.getElementById('currencySelect');
        if (!el) return;

        // Show the currency column (remove d-none)
        const wrapper = el.closest('.d-none');
        if (wrapper) wrapper.classList.remove('d-none');

        el.innerHTML = '';
        if (!this.currencies || this.currencies.length === 0) {
            el.innerHTML = '<option value="SAR">ريال سعودي (SAR)</option>';
            return;
        }

        this.currencies.forEach(c => {
            const opt = document.createElement('option');
            opt.value = c.code;
            opt.textContent = `${c.name || c.code} (${c.symbol || c.code})`;
            if (c.is_default) opt.selected = true;
            el.appendChild(opt);
        });
    },

    populateSelect(elementId, items, valueKey, labelKey, defaultText = "") {
        const el = document.getElementById(elementId);
        if (!el) return;
        el.innerHTML = defaultText ? `<option value="">${defaultText}</option>` : '';
        items.forEach(item => {
            const opt = document.createElement('option');
            opt.value = item[valueKey];
            opt.textContent = typeof labelKey === 'function' ? labelKey(item) : item[labelKey];
            el.appendChild(opt);
        });
    },

    // --- Navigation & Validation ---

    nextStep() {
        if (!this.validateStep(this.step)) return;

        if (this.step < 4) {
            document.getElementById(`step-${this.step}`).classList.remove('active');
            document.getElementById(`stepper-${this.step}`).classList.add('completed');

            this.step++;

            document.getElementById(`step-${this.step}`).classList.add('active');
            this.updateStepperUI();

            if (this.step === 3) this.loadShippingOptions();
            if (this.step === 4) this.updateSummary();
        }
    },

    prevStep() {
        if (this.step > 1) {
            document.getElementById(`step-${this.step}`).classList.remove('active');
            document.getElementById(`stepper-${this.step - 1}`).classList.remove('completed');

            this.step--;

            document.getElementById(`step-${this.step}`).classList.add('active');
            this.updateStepperUI();
        }
    },

    updateStepperUI() {
        // Update active class on stepper
        for (let i = 1; i <= 4; i++) {
            const el = document.getElementById(`stepper-${i}`);
            if (i === this.step) el.classList.add('active');
            else el.classList.remove('active');
        }

        // Buttons
        document.getElementById('prevBtn').style.display = this.step > 1 ? 'inline-block' : 'none';
        document.getElementById('nextBtn').style.display = this.step < 4 ? 'inline-block' : 'none';
        document.getElementById('submitBtn').style.display = this.step === 4 ? 'inline-block' : 'none';
    },

    validateStep(step) {
        if (step === 1) {
            const wh = document.getElementById('warehouseSelect').value;
            if (!wh) {
                if (window.notifier) window.notifier.showToast('يرجى اختيار المستودع أولاً', 'warning');
                return false;
            }
            if (this.cart.length === 0) {
                if (window.notifier) window.notifier.showToast('السلة فارغة. يرجى إضافة منتجات للطلب', 'warning');
                return false;
            }
            return true;
        }

        if (step === 2) {
            if (this.customerMode === 'existing') {
                if (!this.selectedCustomer) {
                    if (window.notifier) window.notifier.showToast('يرجى اختيار العميل', 'warning');
                    return false;
                }
                if (!this.selectedAddressId) {
                    if (window.notifier) window.notifier.showToast('يرجى اختيار أو إضافة عنوان التوصيل للعميل', 'warning');
                    return false;
                }
            } else {
                // Guest validation
                const name = document.getElementById('guestName').value.trim();
                const phone = document.getElementById('guestPhone').value.trim();
                const country = document.getElementById('guestCountry').value;
                const city = document.getElementById('guestCity').value;
                const addr = document.getElementById('guestAddressLine').value.trim();

                if (!name || !phone) {
                    if (window.notifier) window.notifier.showToast('اسـم العميل ورقم الجوال مطلوبان', 'warning');
                    return false;
                }
                if (!country || !city || !addr) {
                    if (window.notifier) window.notifier.showToast('تفاصيل عنوان التوصيل غير مكتملة', 'warning');
                    return false;
                }
            }
            return true;
        }

        if (step === 3) {
            if (!this.selectedShippingId) {
                if (window.notifier) window.notifier.showToast('يرجى اختيار شركة الشحن', 'warning');
                return false;
            }
            if (!this.selectedPaymentMethod) {
                if (window.notifier) window.notifier.showToast('يرجى اختيار طريقة الدفع', 'warning');
                return false;
            }
            return true;
        }

        return true;
    },

    // --- Step 1: Products ---

    loadProducts() {
        const whId = document.getElementById('warehouseSelect').value;
        const addBtn = document.getElementById('addProductBtn');
        if (whId) {
            addBtn.removeAttribute('disabled');
        } else {
            addBtn.setAttribute('disabled', 'true');
        }

        // Clear cart when changing warehouse to avoid overselling bugs
        if (this.cart.length > 0) {
            if (confirm('تغيير المستودع سيؤدي إلى مسح السلة الحالية. هل أنت متأكد؟')) {
                this.cart = [];
                this.updateCartUI();
            } else {
                // Revert select? Too complex, just let it be for now and they clear cart
                this.cart = [];
                this.updateCartUI();
            }
        }
    },

    openProductModal() {
        const whId = document.getElementById('warehouseSelect').value;
        if (!whId) return;

        const modal = new bootstrap.Modal(document.getElementById('productModal'));
        modal.show();
        this.searchProducts('');
    },

    async searchProducts(query) {
        const tbody = document.getElementById('productModalBody');
        const whId = document.getElementById('warehouseSelect').value;

        tbody.innerHTML = '<tr><td colspan="4" class="text-center py-5"><i class="fa-solid fa-spinner fa-spin fa-2x text-primary"></i></td></tr>';

        try {
            const url = `${API_BASE}/orders/products-for-order?warehouse_id=${whId}&search=${encodeURIComponent(query)}`;
            const res = await axios.get(url);

            this.modalProducts = res.data;

            if (this.modalProducts.length === 0) {
                tbody.innerHTML = '<tr><td colspan="4" class="text-center py-5 text-muted">لم يتم العثور على منتجات في هذا المستودع.</td></tr>';
                return;
            }

            tbody.innerHTML = this.modalProducts.map(p => {
                const stock = p.stock || 0;
                const statusHtml = stock > 0 ?
                    `<span class="badge bg-success bg-opacity-10 text-success border border-success">متوفر (${stock})</span>` :
                    `<span class="badge bg-danger bg-opacity-10 text-danger border border-danger">نفذت الكمية</span>`;

                const disabledStr = stock <= 0 ? 'disabled' : '';

                return `
                <tr>
                    <td>
                        <div class="form-check">
                            <input class="form-check-input prod-modal-cb" type="checkbox" value="${p.id}" ${disabledStr} onchange="window.Wizard.updateModalSelectedCount()">
                        </div>
                    </td>
                    <td>
                        <div class="d-flex align-items-center gap-3">
                            <img src="${p.image}" class="rounded border" style="width: 48px; height: 48px; object-fit: cover;">
                            <div>
                                <h6 class="mb-1 text-dark fw-bold">${p.name}</h6>
                                <small class="text-muted" dir="ltr">SKU: ${p.sku}</small>
                            </div>
                        </div>
                    </td>
                    <td class="text-center">${statusHtml}</td>
                    <td class="text-center fw-bold">${p.price.toFixed(2)}</td>
                </tr>
                `;
            }).join('');

        } catch (error) {
            console.error(error);
            tbody.innerHTML = '<tr><td colspan="4" class="text-center py-5 text-danger">حدث خطأ أثناء تحميل المنتجات</td></tr>';
        }
    },

    updateModalSelectedCount() {
        const count = document.querySelectorAll('.prod-modal-cb:checked').length;
        document.getElementById('modalSelectedCount').innerText = count;
    },

    addSelectedProducts() {
        const checkboxes = document.querySelectorAll('.prod-modal-cb:checked');
        let addedCount = 0;

        checkboxes.forEach(cb => {
            const pId = String(cb.value);
            const prodDef = this.modalProducts.find(p => String(p.id) === pId);
            if (prodDef) {
                const existing = this.cart.find(item => String(item.id) === pId);
                if (existing) {
                    if (existing.qty < prodDef.stock) {
                        existing.qty++;
                        addedCount++;
                    }
                } else {
                    this.cart.push({
                        ...prodDef,
                        qty: 1
                    });
                    addedCount++;
                }
            }
        });

        if (addedCount > 0) {
            this.updateCartUI();
            bootstrap.Modal.getInstance(document.getElementById('productModal')).hide();
        } else {
            if (window.notifier) window.notifier.showToast('تمت إضافة المنتجات مسبقاً للسلة', 'info');
        }
    },

    updateQty(id, delta) {
        const item = this.cart.find(i => String(i.id) === String(id));
        if (item) {
            const newQty = item.qty + delta;
            if (newQty > 0 && newQty <= item.stock) {
                item.qty = newQty;
                this.updateCartUI();
            } else if (newQty > item.stock) {
                if (window.notifier) window.notifier.showToast(`الكمية القصوى المتوفرة: ${item.stock}`, 'warning');
            }
        }
    },

    removeProduct(id) {
        this.cart = this.cart.filter(i => String(i.id) !== String(id));
        this.updateCartUI();
    },

    updateCartUI() {
        const tbody = document.getElementById('cartBody');
        if (this.cart.length === 0) {
            tbody.innerHTML = `<tr><td colspan="5" class="text-center text-muted py-5"><i class="fa-solid fa-basket-shopping fa-3x mb-3 opacity-50"></i><p class="mb-0">السلة فارغة. يرجى إضافة المنتجات.</p></td></tr>`;
            return;
        }

        this.totals.subtotal = 0;

        tbody.innerHTML = this.cart.map(item => {
            const lineTotal = item.price * item.qty;
            this.totals.subtotal += lineTotal;

            return `
            <tr>
                <td>
                    <div class="d-flex align-items-center gap-3">
                        <img src="${item.image}" class="rounded border" style="width: 40px; height: 40px; object-fit: cover;">
                        <div>
                            <div class="fw-bold fs-6">${item.name}</div>
                            <small class="text-muted" dir="ltr">${item.sku}</small>
                        </div>
                    </div>
                </td>
                <td class="text-center">${item.price.toFixed(2)}</td>
                <td class="text-center">
                    <div class="input-group input-group-sm mx-auto" style="width: 100px;">
                        <button class="btn btn-outline-secondary" type="button" onclick="window.Wizard.updateQty('${item.id}', -1)">-</button>
                        <input type="text" class="form-control text-center bg-white" readonly value="${item.qty}">
                        <button class="btn btn-outline-secondary" type="button" onclick="window.Wizard.updateQty('${item.id}', 1)">+</button>
                    </div>
                </td>
                <td class="text-center fw-bold">${lineTotal.toFixed(2)}</td>
                <td class="text-center">
                    <button class="btn btn-sm btn-light text-danger" onclick="window.Wizard.removeProduct('${item.id}')"><i class="fa-solid fa-trash"></i></button>
                </td>
            </tr>
            `;
        }).join('');
    },

    // --- Step 2: Customer ---

    setCustomerMode(mode) {
        this.customerMode = mode;
        const addressSection = document.getElementById('addressSection');
        if (mode === 'guest') {
            addressSection.style.display = 'block';
            document.getElementById('guestAddressForm').style.display = 'block';
            document.getElementById('addressList').style.display = 'none';
            document.getElementById('addAddressBtn').style.display = 'none';
        } else {
            if (this.selectedCustomer) {
                addressSection.style.display = 'block';
                document.getElementById('addressList').style.display = 'flex';
                document.getElementById('addAddressBtn').style.display = 'block';
            } else {
                addressSection.style.display = 'none';
            }
            document.getElementById('guestAddressForm').style.display = 'none';
        }
    },

    async searchCustomer(query) {
        if (!query || query.length < 2) {
            document.getElementById('customerSearchResults').style.display = 'none';
            return;
        }

        try {
            const res = await axios.get(`${API_BASE}/customers?search=${encodeURIComponent(query)}&limit=5`);
            const dropdown = document.getElementById('customerSearchResults');

            if (res.data.customers && res.data.customers.length > 0) {
                dropdown.innerHTML = res.data.customers.map(c => `
                    <div class="customer-result" onclick="window.Wizard.selectCustomer(${c.id}, '${(c.name || '').replace(/'/g, "\\'")}', '${c.mobile || ''}')">
                        <div class="d-flex align-items-center">
                            <div class="bg-light rounded-circle p-2 me-3"><i class="fa-solid fa-user text-primary"></i></div>
                            <div>
                                <div class="fw-bold text-dark">${c.name || 'بدون اسم'}</div>
                                <div class="small text-muted" dir="ltr">${c.mobile || c.email || 'لا يوجد معلومات اتصال'}</div>
                            </div>
                        </div>
                    </div>
                `).join('');
                dropdown.style.display = 'block';
            } else {
                dropdown.innerHTML = '<div class="p-3 text-muted text-center">لم يتم العثور على نتائج</div>';
                dropdown.style.display = 'block';
            }
        } catch (error) {
            console.error('Search error', error);
        }
    },

    selectCustomer(id, name, phone) {
        this.selectedCustomer = { id, name, phone };

        document.getElementById('scNameText').innerText = name;
        document.getElementById('scPhoneText').innerText = phone || '---';

        document.getElementById('customerSearch').value = '';
        document.getElementById('customerSearchResults').style.display = 'none';
        document.getElementById('customerSearch').parentElement.style.display = 'none';
        document.getElementById('selectedCustomerInfo').classList.remove('d-none');

        this.loadCustomerAddresses(id);

        // Show Address Section
        document.getElementById('addressSection').style.display = 'block';
        document.getElementById('addressList').style.display = 'flex';
        document.getElementById('addAddressBtn').style.display = 'inline-block';
    },

    clearSelectedCustomer() {
        this.selectedCustomer = null;
        this.selectedAddressId = null;
        this.customerAddresses = [];

        document.getElementById('customerSearch').parentElement.style.display = 'flex';
        document.getElementById('selectedCustomerInfo').classList.add('d-none');
        document.getElementById('addressSection').style.display = 'none';
    },

    async loadCustomerAddresses(customerId) {
        const container = document.getElementById('addressList');
        container.innerHTML = '<div class="col-12 text-center py-3"><i class="fa-solid fa-spinner fa-spin text-primary"></i></div>';

        try {
            const res = await axios.get(`${API_BASE}/customers/${customerId}/addresses`);
            this.customerAddresses = res.data;

            if (this.customerAddresses.length === 0) {
                container.innerHTML = `
                    <div class="col-12">
                        <div class="alert alert-warning mb-0 border-0 bg-warning bg-opacity-10 d-flex align-items-center">
                            <i class="fa-solid fa-triangle-exclamation fs-4 me-3 text-warning"></i>
                            <div>هذا العميل لا يمتلك أي عناوين توصيل محفوظة. يرجى إضافة عنوان جديد له للتمكن من إتمام الطلب الشحن.</div>
                        </div>
                    </div>`;
                return;
            }

            this.renderAddresses();

            // Auto select default if any
            const defaultAddr = this.customerAddresses.find(a => a.is_default);
            if (defaultAddr) this.selectAddress(defaultAddr.id);
            else this.selectAddress(this.customerAddresses[0].id);

        } catch (error) {
            console.error('Failed to load addresses', error);
            container.innerHTML = '<div class="col-12 text-danger">حدث خطأ في تحميل العناوين</div>';
        }
    },

    renderAddresses() {
        const container = document.getElementById('addressList');
        container.innerHTML = this.customerAddresses.map(a => `
            <div class="col-md-6 mb-3">
                <div class="address-card ${this.selectedAddressId === a.id ? 'active' : ''}" onclick="window.Wizard.selectAddress(${a.id})">
                    <div class="d-flex justify-content-between mb-2">
                        <h6 class="fw-bold mb-0">${a.label || 'عنوان'} ${a.is_default ? '<span class="badge bg-primary ms-2 px-2 py-1" style="font-size:0.65rem;">افتراضي</span>' : ''}</h6>
                        ${this.selectedAddressId === a.id ? '<i class="fa-solid fa-circle-check text-primary fs-5"></i>' : '<i class="fa-regular fa-circle text-muted fs-5"></i>'}
                    </div>
                    <div class="small text-muted mt-2 lh-lg flex-grow-1">
                        <div><strong>المستلم:</strong> ${a.full_name} <span dir="ltr">${a.phone}</span></div>
                        <div><i class="fa-solid fa-location-dot me-1"></i> ${a.address_line_1}</div>
                        <div>${a.city}، ${a.country}</div>
                    </div>
                </div>
            </div>
        `).join('');
    },

    selectAddress(id) {
        this.selectedAddressId = id;
        this.renderAddresses(); // re-render to update active class
    },

    async loadCities(countrySelectId, citySelectId) {
        const cCode = document.getElementById(countrySelectId).value;
        const citySelect = document.getElementById(citySelectId);

        if (!cCode) {
            citySelect.innerHTML = '<option value="">اختر الدولة أولاً</option>';
            citySelect.disabled = true;
            return;
        }

        citySelect.innerHTML = '<option value="">جاري التحميل...</option>';
        try {
            const res = await axios.get(`/api/logistics/shipping-zones/cities?country_code=${cCode}`);
            const cities = res.data.cities;

            citySelect.innerHTML = '<option value="">اختر المدينة</option>';
            cities.forEach(c => {
                const opt = document.createElement('option');
                opt.value = c;
                opt.textContent = c;
                citySelect.appendChild(opt);
            });
            citySelect.disabled = false;
        } catch (e) {
            citySelect.innerHTML = '<option value="">خطأ في التحميل</option>';
            console.error(e);
        }
    },

    openAddressModal() {
        if (!this.selectedCustomer) {
            if (window.notifier) window.notifier.showToast('حدث خطأ. العميل غير محدد.', 'danger');
            return;
        }
        document.getElementById('addAddressForm').reset();
        document.getElementById('modalAddName').value = this.selectedCustomer.name;
        document.getElementById('modalAddPhone').value = this.selectedCustomer.phone;

        const modal = new bootstrap.Modal(document.getElementById('addressModal'));
        modal.show();
    },

    async saveNewAddress() {
        const form = document.getElementById('addAddressForm');
        if (!form.checkValidity()) {
            form.reportValidity();
            return;
        }

        const data = {
            full_name: document.getElementById('modalAddName').value,
            phone: document.getElementById('modalAddPhone').value,
            country: document.getElementById('modalCountry').value,
            city: document.getElementById('modalCity').value,
            address_line_1: document.getElementById('modalAddLine').value,
            is_default: document.getElementById('modalAddDefault').checked,
            label: "عنوان جديد"
        };

        try {
            await axios.post(`${API_BASE}/customers/${this.selectedCustomer.id}/addresses`, data);
            bootstrap.Modal.getInstance(document.getElementById('addressModal')).hide();
            if (window.notifier) window.notifier.showToast('تم إضافة العنوان بنجاح', 'success');
            await this.loadCustomerAddresses(this.selectedCustomer.id);
        } catch (error) {
            console.error(error);
            if (window.notifier) window.notifier.showToast('حدث خطأ أثناء حفظ العنوان', 'danger');
        }
    },

    // --- Step 3: Shipping & Payment ---

    async loadShippingOptions() {
        const loading = document.getElementById('shippingLoading');
        const container = document.getElementById('shippingOptionsContainer');

        container.innerHTML = '';
        loading.style.display = 'block';

        try {
            // Load all active shipping companies directly
            const res = await axios.get(`${API_BASE}/shipping-companies?status=active&per_page=50`);
            console.log('Shipping companies response:', res.data);

            const companies = res.data.companies || [];

            // Map to shipping options format
            this.shippingOptions = companies.map(c => ({
                company_id: c.id,
                company_name: c.name,
                company_logo: c.logo_url || null,
                method_name: c.integration_type === 'api' ? 'توصيل سريع' : 'توصيل قياسي',
                cost: 0, // Will be calculated by backend on submit
                estimated_days: null
            }));

            loading.style.display = 'none';

            if (this.shippingOptions.length === 0) {
                container.innerHTML = `<div class="col-12">
                    <div class="alert alert-warning mb-0 d-flex align-items-center gap-3">
                        <i class="fa-solid fa-triangle-exclamation fa-2x text-warning"></i>
                        <div>
                            <strong>لا توجد شركات شحن نشطة</strong><br>
                            <small>يرجى إضافة شركات شحن من قسم <a href="/logistics/companies" target="_blank">اللوجستيات ← شركات الشحن</a> وتفعيلها.</small>
                        </div>
                    </div>
                </div>`;
                return;
            }

            this.renderShippingOptions();

            // Auto select first
            if (this.shippingOptions.length > 0) {
                this.selectShipping(this.shippingOptions[0].company_id);
            }

        } catch (error) {
            console.error('Shipping load error:', error);
            console.error('Response:', error.response?.data);
            loading.style.display = 'none';
            container.innerHTML = `<div class="col-12">
                <div class="alert alert-danger mb-0">
                    <i class="fa-solid fa-exclamation-circle me-2"></i>
                    حدث خطأ أثناء تحميل شركات الشحن: ${error.response?.data?.detail || error.message}
                </div>
            </div>`;
        }
    },

    renderShippingOptions() {
        const container = document.getElementById('shippingOptionsContainer');
        container.innerHTML = this.shippingOptions.map(opt => `
            <div class="col-md-6 col-lg-4">
                <div class="shipping-method-card ${this.selectedShippingId === opt.company_id ? 'active' : ''}" onclick="window.Wizard.selectShipping(${opt.company_id})">
                    <div class="shipping-method-icon">
                        ${opt.company_logo ? `<img src="${opt.company_logo}" alt="${opt.company_name}">` : '<i class="fa-solid fa-truck-fast"></i>'}
                    </div>
                    <div class="flex-grow-1">
                        <h6 class="fw-bold mb-1">${opt.company_name}</h6>
                        <small class="text-muted d-block">${opt.method_name || 'توصيل قياسي'}</small>
                    </div>
                    <div class="text-end">
                        <div class="fw-bold text-primary">${opt.cost === 0 ? 'شحن مجاني' : `${opt.cost.toFixed(2)} SAR`}</div>
                    </div>
                </div>
            </div>
        `).join('');
    },

    selectShipping(companyId) {
        this.selectedShippingId = companyId;
        this.renderShippingOptions();

        const opt = this.shippingOptions.find(o => o.company_id === companyId);
        if (opt) {
            this.totals.shipping = opt.cost;
        }
    },

    renderPaymentMethods() {
        const container = document.getElementById('paymentOptionsContainer');
        // Manual static additions for POS
        const methods = [
            { id: 'cod', name: 'الدفع عند الاستلام', icon: 'fa-money-bill-wave' },
            { id: 'transfer', name: 'حوالة بنكية', icon: 'fa-building-columns' },
            ...this.paymentMethods.map(p => ({
                id: p.slug || p.id,
                name: p.provider_name,
                icon: 'fa-credit-card'
            }))
        ];

        container.innerHTML = methods.map(m => `
            <div class="col-md-6 col-lg-4">
                <div class="payment-method-card ${this.selectedPaymentMethod === m.id ? 'active' : ''}" onclick="window.Wizard.selectPayment('${m.id}')">
                    <div class="payment-method-icon"><i class="fa-solid ${m.icon}"></i></div>
                    <div class="fw-bold flex-grow-1">${m.name}</div>
                    ${this.selectedPaymentMethod === m.id ? '<i class="fa-solid fa-circle-check text-primary fs-5"></i>' : '<i class="fa-regular fa-circle text-muted fs-5"></i>'}
                </div>
            </div>
        `).join('');
    },

    selectPayment(methodId) {
        this.selectedPaymentMethod = methodId;
        this.renderPaymentMethods();
    },

    // --- Step 4: Summary ---

    updateSummary() {
        const tbody = document.getElementById('summaryCartBody');
        tbody.innerHTML = this.cart.map(item => `
            <tr>
                <td>
                    <div class="fw-bold text-dark">${item.name}</div>
                    <small class="text-muted" dir="ltr">${item.sku}</small>
                </td>
                <td class="text-center">${item.price.toFixed(2)}</td>
                <td class="text-center fw-bold">${item.qty}</td>
                <td class="text-end fw-bold text-primary">${(item.price * item.qty).toFixed(2)}</td>
            </tr>
        `).join('');

        if (this.customerMode === 'existing' && this.selectedCustomer) {
            document.getElementById('summaryCustomerName').innerText = this.selectedCustomer.name;
            document.getElementById('summaryCustomerPhone').innerText = this.selectedCustomer.phone;

            const addr = this.customerAddresses.find(a => a.id === this.selectedAddressId);
            if (addr) {
                document.getElementById('summaryCustomerAddress').innerText = `${addr.city}، ${addr.country} - ${addr.address_line_1}`;
            }
        } else {
            document.getElementById('summaryCustomerName').innerText = document.getElementById('guestName').value;
            document.getElementById('summaryCustomerPhone').innerText = document.getElementById('guestPhone').value;

            const c = document.getElementById('guestCity').value;
            const co = document.getElementById('guestCountry').options[document.getElementById('guestCountry').selectedIndex].text;
            const al = document.getElementById('guestAddressLine').value;
            document.getElementById('summaryCustomerAddress').innerText = `${c}، ${co} - ${al}`;
        }

        const shipOpt = this.shippingOptions.find(o => o.company_id === this.selectedShippingId);
        document.getElementById('summaryShippingName').innerText = shipOpt ? shipOpt.company_name : '';

        // Simple UI name mapping for payment method
        const pmLabel = document.getElementById('paymentOptionsContainer').querySelector(`.payment-method-card.active .flex-grow-1`)?.innerText || this.selectedPaymentMethod;
        document.getElementById('summaryPaymentName').innerText = pmLabel;

        // Final Total Calculation (Simplified: API will do official calc)
        // Store settings might have 15% inclusive or exclusive, for frontend display we'll do simple sum.
        this.totals.total = this.totals.subtotal + this.totals.shipping;

        document.getElementById('summarySubtotal').innerText = `${this.totals.subtotal.toFixed(2)} SAR`;
        document.getElementById('summaryShipping').innerText = this.totals.shipping === 0 ? 'مجاني' : `${this.totals.shipping.toFixed(2)} SAR`;
        document.getElementById('summaryTotal').innerText = `${this.totals.total.toFixed(2)} SAR`;
    },

    async submitOrder() {
        const btn = document.getElementById('submitBtn');
        btn.disabled = true;
        btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin me-1"></i> جاري الإنشاء...';

        try {
            const payload = {
                items: this.cart.map(item => ({ variant_id: String(item.id), quantity: item.qty })),
                payment_method: this.selectedPaymentMethod,
                shipping_company: this.selectedShippingId,
                warehouse_id: parseInt(document.getElementById('warehouseSelect').value),
                notes: document.getElementById('orderNotes').value,
            };

            if (this.customerMode === 'existing') {
                payload.customer_id = this.selectedCustomer.id;
                // Add address ID or data so backend knows which to use for this order's snapshot
                const addr = this.customerAddresses.find(a => a.id === this.selectedAddressId);
                if (addr) {
                    payload.address_data = {
                        full_name: addr.full_name,
                        phone: addr.phone,
                        city: addr.city,
                        country: addr.country,
                        address_line_1: addr.address_line_1
                    };
                }
            } else {
                payload.guest_name = document.getElementById('guestName').value;
                payload.guest_phone = document.getElementById('guestPhone').value;
                payload.guest_email = document.getElementById('guestEmail').value;

                payload.address_data = {
                    full_name: payload.guest_name,
                    phone: payload.guest_phone,
                    city: document.getElementById('guestCity').value,
                    country: document.getElementById('guestCountry').options[document.getElementById('guestCountry').selectedIndex].text,
                    address_line_1: document.getElementById('guestAddressLine').value
                };
            }

            const res = await axios.post(`${API_BASE}/orders`, payload);
            if (res.data && res.data.id) {
                if (window.notifier) window.notifier.showToast('تم إنشاء الطلب بنجاح', 'success');
                setTimeout(() => {
                    window.location.href = `/orders/${res.data.id}`;
                }, 1000);
            }
        } catch (error) {
            console.error('Submit Error:', error);
            const msg = error.response?.data?.detail || 'حدث خطأ أثناء إنشاء الطلب. يرجى المحاولة مرة أخرى.';
            if (window.notifier) window.notifier.showToast(msg, 'danger');
            btn.disabled = false;
            btn.innerHTML = 'تأكيد الطلب واعتماده <i class="fa-solid fa-check ms-2"></i>';
        }
    }
};

document.addEventListener('DOMContentLoaded', () => {
    if (window.Wizard) {
        window.Wizard.init();
    }
});
