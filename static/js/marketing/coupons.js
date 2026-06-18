/**
 * Coupons Management Logic
 * Handles the creation and editing of coupons, including dynamic field toggling
 * and product/category selection.
 */

// State for selected items (products or categories)
let selectedItems = [];
let selectionType = null; // 'specific_products' or 'specific_categories'

document.addEventListener('DOMContentLoaded', function () {
    // Initialize UI based on current state (useful for edit mode or default values)
    toggleDiscountFields();
    toggleScopeFields();

    // Initialize form submission handler
    const form = document.getElementById('couponForm');
    if (form) {
        form.addEventListener('submit', handleFormSubmit);
    }

    // Load data if in edit mode
    if (typeof EDIT_COUPON_ID !== 'undefined' && EDIT_COUPON_ID) {
        loadCouponData(EDIT_COUPON_ID);
    }
});

/**
 * Loads existing coupon data for editing
 */
async function loadCouponData(id) {
    try {
        const response = await fetch(`/api/marketing/coupons/${id}`);
        if (!response.ok) throw new Error('Failed to load coupon data');

        const data = await response.json();

        // Populate basic fields
        document.querySelector('input[name="description"]').value = data.description || '';
        document.querySelector('input[name="code"]').value = data.code || '';
        document.querySelector('select[name="discount_type"]').value = data.discount_type;
        document.querySelector('input[name="value"]').value = data.value;
        document.querySelector('input[name="max_discount_value"]').value = data.max_discount_value || '';
        document.querySelector('input[name="min_spend"]').value = data.min_spend;
        document.querySelector('input[name="usage_limit"]').value = data.usage_limit || '';
        document.querySelector('input[name="usage_limit_per_user"]').value = data.usage_limit_per_user || '';

        // Checkboxes
        document.querySelector('input[name="free_shipping"]').checked = data.free_shipping;
        document.querySelector('input[name="exclude_discounted_products"]').checked = data.exclude_discounted_products;

        // Invalid from/to splitting
        if (data.valid_from) {
            const dt = new Date(data.valid_from);
            document.querySelector('input[name="valid_from_date"]').value = dt.toISOString().split('T')[0];
            document.querySelector('input[name="valid_from_time"]').value = dt.toTimeString().slice(0, 5);
        }
        if (data.valid_until) {
            const dt = new Date(data.valid_until);
            document.querySelector('input[name="valid_until_date"]').value = dt.toISOString().split('T')[0];
            document.querySelector('input[name="valid_until_time"]').value = dt.toTimeString().slice(0, 5);
        }

        // Sales Channels (data.sales_channels is dict/object e.g. {web: true})
        const channels = data.sales_channels || {};
        // If it's a list (from my previous submit implementation), handle that too
        if (Array.isArray(channels)) {
            document.querySelector('input[name="channel_web"]').checked = channels.includes('web');
            document.querySelector('input[name="channel_app"]').checked = channels.includes('app');
            document.querySelector('input[name="channel_pos"]').checked = channels.includes('pos');
        } else {
            document.querySelector('input[name="channel_web"]').checked = !!channels.web;
            document.querySelector('input[name="channel_app"]').checked = !!channels.app;
            document.querySelector('input[name="channel_pos"]').checked = !!channels.pos;
        }

        // New Fields (if backend supported them, but we populate if present in response)
        if (data.coupon_type) document.querySelector('select[name="coupon_type"]').value = data.coupon_type;
        if (data.application_method) document.querySelector('select[name="application_method"]').value = data.application_method;

        // Applicable To
        const applicableRadios = document.querySelectorAll('input[name="applicable_to"]');
        for (const radio of applicableRadios) {
            if (radio.value === data.applicable_to) {
                radio.checked = true;
                break;
            }
        }

        // Refresh Toggles
        toggleDiscountFields();
        toggleScopeFields();

        // Selected Items (Products/Categories)
        if (data.applicable_to === 'specific_products' && data.product_ids && data.product_ids.length > 0) {
            await fetchAndPopulateItems('product', data.product_ids);
        } else if (data.applicable_to === 'specific_categories' && data.category_ids && data.category_ids.length > 0) {
            await fetchAndPopulateItems('category', data.category_ids);
        }

    } catch (error) {
        console.error('Error loading coupon:', error);
        alert('حدث خطأ أثناء تحميل بيانات الكوبون');
    }
}

async function fetchAndPopulateItems(type, ids) {
    selectedItems = [];
    const container = document.getElementById('selectedItemsContainer');
    container.innerHTML = '<span class="text-muted small"><i class="fa-solid fa-spinner fa-spin"></i> جاري تحميل العناصر المختارة...</span>';

    // We need to fetch names. 
    // Optimization: fetch details for each ID.
    const promises = ids.map(async (id) => {
        try {
            if (type === 'product') {
                const res = await fetch(`/api/products/${id}`);
                if (res.ok) {
                    const p = await res.json();
                    return { id: p.id, name: p.name };
                }
            } else {
                // Categories: we don't have direct GET /api/categories/{id} confirmed.
                // Fallback: Show ID
                return { id: id, name: `تصنيف #${id}` };
            }
        } catch (e) {
            return { id: id, name: `العنصر #${id}` };
        }
        return null;
    });

    const results = (await Promise.all(promises)).filter(i => i !== null);
    selectedItems = results;
    updateSelectedItemsUI();
}

/**
 * Generates a random uppercase alphanumeric coupon code
 */
function generateCode() {
    const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
    let result = '';
    for (let i = 0; i < 8; i++) {
        result += chars.charAt(Math.floor(Math.random() * chars.length));
    }
    document.querySelector('input[name="code"]').value = result;
}

/**
 * Toggles visibility of discount value fields based on selected type
 */
function toggleDiscountFields() {
    const type = document.getElementById('discountType').value;
    const valueField = document.getElementById('valueField');
    const maxDiscountField = document.getElementById('maxDiscountField');
    const freeShippingWrapper = document.getElementById('freeShippingCheckWrapper');

    // Reset visibility
    valueField.style.display = 'block';
    maxDiscountField.style.display = 'none';
    freeShippingWrapper.style.display = 'none';

    // Adjust based on type
    if (type === 'percentage') {
        maxDiscountField.style.display = 'block';
    } else if (type === 'free_shipping') {
        valueField.style.display = 'none';
    } else {
        // fixed_amount: show value, hide max, show free shipping check option
        freeShippingWrapper.style.display = 'block';
    }

    if (type === 'percentage') {
        freeShippingWrapper.style.display = 'block';
    }
}

/**
 * Toggles visibility of Scope (Product/Category) selection fields
 */
function toggleScopeFields() {
    const scopeInput = document.querySelector('input[name="applicable_to"]:checked');
    if (!scopeInput) return; // Guard clause
    const scope = scopeInput.value;

    const selectionArea = document.getElementById('scopeSelectionArea');
    const selectionTitle = document.getElementById('selectionTitle');

    if (scope === 'all') {
        selectionArea.style.display = 'none';
        selectionType = null;
    } else {
        selectionArea.style.display = 'block';
        if (scope === 'specific_categories') {
            selectionTitle.textContent = 'التصنيفات المختارة:';
            selectionType = 'specific_categories';
        } else if (scope === 'specific_products') {
            selectionTitle.textContent = 'المنتجات المختارة:';
            selectionType = 'specific_products';
        }
    }
}

/**
 * Opens the selection modal and resets search
 */
function openSelectionModal() {
    const modal = new bootstrap.Modal(document.getElementById('selectionModal'));
    document.getElementById('searchItemsInput').value = '';
    document.getElementById('itemsList').innerHTML = '<div class="text-center p-3"><i class="fa-solid fa-spinner fa-spin"></i> جاري التحميل...</div>';
    modal.show();
    // Auto-load all items when modal opens
    searchItems();
}

/**
 * Searches for products or categories via API
 */
async function searchItems() {
    const query = document.getElementById('searchItemsInput').value.trim();

    const listContainer = document.getElementById('itemsList');
    listContainer.innerHTML = '<div class="text-center p-3"><i class="fa-solid fa-spinner fa-spin"></i> جاري البحث...</div>';

    try {
        let url = '';
        if (selectionType === 'specific_products') {
            url = query
                ? `/api/marketing/util/search-products?q=${encodeURIComponent(query)}`
                : '/api/marketing/util/search-products';
        } else {
            url = query
                ? `/api/marketing/util/search-categories?q=${encodeURIComponent(query)}`
                : '/api/marketing/util/search-categories';
        }

        const response = await fetch(url);
        if (!response.ok) throw new Error('Search failed');

        const items = await response.json();
        renderSearchResults(items);

    } catch (error) {
        console.error('Error:', error);
        listContainer.innerHTML = '<div class="text-danger p-3">حدث خطأ أثناء البحث. حاول مرة أخرى.</div>';
    }
}

/**
 * Renders search results in the modal
 */
function renderSearchResults(items) {
    const listContainer = document.getElementById('itemsList');
    listContainer.innerHTML = '';

    if (items.length === 0) {
        listContainer.innerHTML = '<div class="text-center p-3 text-muted">لا توجد نتائج</div>';
        return;
    }

    items.forEach(item => {
        const isSelected = selectedItems.some(i => i.id == item.id);
        const div = document.createElement('div');
        div.className = 'list-group-item d-flex justify-content-between align-items-center';
        div.innerHTML = `
            <div>
                <span class="fw-bold">${item.name}</span>
                ${item.sku ? `<br><small class="text-muted">SKU: ${item.sku}</small>` : ''}
            </div>
            <div class="form-check">
                <input class="form-check-input item-checkbox" type="checkbox" value="${item.id}" data-name="${item.name}" ${isSelected ? 'checked' : ''}>
            </div>
        `;
        listContainer.appendChild(div);
    });
}

/**
 * Confirms selection from modal and updates UI
 */
function confirmSelection() {
    const checkboxes = document.querySelectorAll('.item-checkbox:checked');

    checkboxes.forEach(cb => {
        const id = cb.value;
        const name = cb.getAttribute('data-name');
        if (!selectedItems.some(i => i.id == id)) {
            selectedItems.push({ id, name });
        }
    });

    updateSelectedItemsUI();

    // Close modal
    const modalEl = document.getElementById('selectionModal');
    const modal = bootstrap.Modal.getInstance(modalEl);
    modal.hide();
}

/**
 * Updates the Selected Items display and hidden inputs
 */
function updateSelectedItemsUI() {
    const container = document.getElementById('selectedItemsContainer');
    const inputProducts = document.getElementById('productIdsInput');
    const inputCategories = document.getElementById('categoryIdsInput');

    container.innerHTML = '';

    if (selectedItems.length === 0) {
        container.innerHTML = '<span class="text-muted small">لم يتم اختيار عناصر بعد.</span>';
        if (inputProducts) inputProducts.value = '';
        if (inputCategories) inputCategories.value = '';
        return;
    }

    const ids = [];
    selectedItems.forEach((item, index) => {
        ids.push(item.id);

        const badge = document.createElement('span');
        badge.className = 'badge bg-primary d-flex align-items-center gap-2 p-2';
        badge.innerHTML = `
            ${item.name}
            <i class="fa-solid fa-xmark" style="cursor:pointer;" onclick="removeItem(${index})"></i>
        `;
        container.appendChild(badge);
    });
}

/**
 * Removes an item from selection
 */
function removeItem(index) {
    selectedItems.splice(index, 1);
    updateSelectedItemsUI();
}

/**
 * Handles form submission
 */
async function handleFormSubmit(e) {
    e.preventDefault();

    const form = e.target;
    // Collect data
    const formData = new FormData(form);
    const data = Object.fromEntries(formData.entries());

    // Checkboxes
    data.free_shipping = form.querySelector('[name="free_shipping"]').checked;
    data.exclude_discounted_products = form.querySelector('[name="exclude_discounted_products"]').checked;
    data.channel_web = form.querySelector('[name="channel_web"]').checked;
    data.channel_app = form.querySelector('[name="channel_app"]').checked;
    data.channel_pos = form.querySelector('[name="channel_pos"]').checked;

    // Construct sales_channels list
    const sales_channels = [];
    if (data.channel_web) sales_channels.push('web');
    if (data.channel_app) sales_channels.push('app');
    if (data.channel_pos) sales_channels.push('pos');
    // Also support dict format if backend expects it
    const sales_channels_dict = {
        web: data.channel_web,
        app: data.channel_app,
        pos: data.channel_pos
    };

    // Clean up basic types
    const payload = {
        code: data.code,
        description: data.description,
        discount_type: data.discount_type,
        value: parseFloat(data.value) || 0,
        max_discount_value: data.max_discount_value ? parseFloat(data.max_discount_value) : null,
        free_shipping: data.free_shipping,
        min_spend: parseFloat(data.min_spend) || 0,
        usage_limit: data.usage_limit ? parseInt(data.usage_limit) : null,
        usage_limit_per_user: data.usage_limit_per_user ? parseInt(data.usage_limit_per_user) : null,
        applicable_to: data.applicable_to,
        exclude_discounted_products: data.exclude_discounted_products,
        valid_from: data.valid_from_date ? `${data.valid_from_date}T${data.valid_from_time || '00:00:00'}` : null,
        valid_until: data.valid_until_date ? `${data.valid_until_date}T${data.valid_until_time || '23:59:59'}` : null,

        // Use dict for sales_channels as per schema hint (though routes.py code seemed to take it from model... schema says dict)
        sales_channels: sales_channels_dict,

        // New fields
        coupon_type: data.coupon_type || 'single',
        application_method: data.application_method || 'manual'
    };

    // Add arrays
    if (payload.applicable_to === 'specific_products') {
        payload.product_ids = selectedItems.map(i => i.id.toString()); // Schema says list[str] (UUIDs?)
    } else if (payload.applicable_to === 'specific_categories') {
        payload.category_ids = selectedItems.map(i => i.id.toString());
    }

    // Send Request
    const btn = form.querySelector('button[type="submit"]');
    const originalText = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> جاري الحفظ...';

    try {
        const url = (typeof EDIT_COUPON_ID !== 'undefined' && EDIT_COUPON_ID) ? `/api/marketing/coupons/${EDIT_COUPON_ID}` : '/api/marketing/coupons';
        const method = (typeof EDIT_COUPON_ID !== 'undefined' && EDIT_COUPON_ID) ? 'PUT' : 'POST';

        const response = await fetch(url, {
            method: method,
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(payload)
        });

        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || 'Failed to save coupon');
        }

        // Success
        alert('تم حفظ الكوبون بنجاح');
        window.location.href = '/marketing/coupons';

    } catch (error) {
        console.error(error);
        alert(`حدث خطأ: ${error.message}`);
        btn.disabled = false;
        btn.innerHTML = originalText;
    }
}
