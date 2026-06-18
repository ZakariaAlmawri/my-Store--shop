/* Store Menu Builder JS - Enhanced Version */

document.addEventListener('DOMContentLoaded', () => {
    initDragAndDrop();
    loadLegalPages();
    loadCategoriesForFilter();
    checkEmptyState();
});

// --- State Management ---
let currentEditingId = null;
let menuItemModal = null;
let productSelectorModal = null;
let categorySelectorModal = null;

// Product Selector State
let selectedProductsMap = new Map(); // Stores selected product objects
let currentProductsList = []; // Stores currently visible products in table

// --- Main Menu Item Modal ---

function openAddMenuModal() {
    currentEditingId = null;
    document.getElementById('modalTitle').innerText = 'إضافة عنصر للقائمة';
    document.getElementById('itemId').value = '';

    // Reset Form
    document.getElementById('itemLabelAr').value = '';
    document.getElementById('itemLabelEn').value = '';

    // Reset Link Type
    const linkTypeSelect = document.getElementById('itemLinkType');
    linkTypeSelect.value = '';
    handleLinkTypeChange();

    resetDynamicFields();

    if (!menuItemModal) menuItemModal = new bootstrap.Modal(document.getElementById('menuItemModal'));
    menuItemModal.show();
}

function resetDynamicFields() {
    document.getElementById('selectedProductName').value = '';
    document.getElementById('selectedProductId').value = '';
    document.getElementById('selectedCategoryName').value = '';
    document.getElementById('selectedCategoryId').value = '';
    document.getElementById('selectedLegalPage').value = '';
    document.getElementById('selectedCustomPage').value = '';
    document.getElementById('externalUrl').value = '';
    // Clear product selection map when starting fresh add
    if (!currentEditingId) {
        selectedProductsMap.clear();
    }
}

function handleLinkTypeChange() {
    const type = document.getElementById('itemLinkType').value;
    const contentArea = document.getElementById('linkContentArea');

    contentArea.querySelectorAll('.link-type-content').forEach(el => el.classList.add('d-none'));

    if (type) {
        const selectedContent = document.getElementById(`type-${type}`);
        if (selectedContent) selectedContent.classList.remove('d-none');
    }
}

// --- Product Selector Logic (Multi-select) ---

function openProductSelector() {
    if (!productSelectorModal) productSelectorModal = new bootstrap.Modal(document.getElementById('productSelectorModal'));
    productSelectorModal.show();

    // If we are in "Edit" mode and have a product selected, ensure it's in the map
    if (currentEditingId) {
        const currentId = document.getElementById('selectedProductId').value;
        const currentName = document.getElementById('selectedProductName').value;
        if (currentId && !selectedProductsMap.has(currentId)) {
            selectedProductsMap.clear(); // Ensure only one is selected for edit
            selectedProductsMap.set(currentId, { id: currentId, name: currentName });
        }
    }

    searchProducts();
}

async function loadCategoriesForFilter() {
    try {
        const res = await fetch('/catalog/api/categories/list?page_size=100');
        const data = await res.json();
        const select = document.getElementById('productCategoryFilter');
        // Clear existing except first
        select.innerHTML = '<option value="">كل التصنيفات</option>';
        if (data.items) {
            data.items.forEach(c => {
                const opt = document.createElement('option');
                opt.value = c.id;
                opt.text = c.name;
                select.appendChild(opt);
            });
        }
    } catch (e) { console.error('Error loading filters:', e); }
}

async function searchProducts() {
    const query = document.getElementById('productSearch').value;
    const categoryId = document.getElementById('productCategoryFilter').value;
    const hideOutOfStock = document.getElementById('hideOutOfStock').checked;

    const tableBody = document.getElementById('productTableBody');
    const loader = document.getElementById('productLoader');
    const emptyState = document.getElementById('productEmpty');

    tableBody.innerHTML = '';
    loader.classList.remove('d-none');
    emptyState.classList.add('d-none');

    try {
        let url = '/catalog/api/products?page_size=20';
        if (query) url += `&search=${encodeURIComponent(query)}`;
        if (categoryId) url += `&category_id=${categoryId}`;
        if (hideOutOfStock) url += `&stock_status=in`;

        const res = await fetch(url);
        const data = await res.json();

        currentProductsList = data.items || [];

        loader.classList.add('d-none');

        if (currentProductsList.length === 0) {
            emptyState.classList.remove('d-none');
            return;
        }

        renderProductTable(currentProductsList);

    } catch (error) {
        console.error('Error fetching products:', error);
        loader.classList.add('d-none');
        tableBody.innerHTML = '<tr><td colspan="5" class="text-center text-danger">حدث خطأ أثناء تحميل البيانات</td></tr>';
    }
}

function renderProductTable(products) {
    const tbody = document.getElementById('productTableBody');
    tbody.innerHTML = '';

    products.forEach(p => {
        const tr = document.createElement('tr');
        const isSelected = selectedProductsMap.has(String(p.id));

        // Status Badge Logic
        let statusBadge = '';
        if (p.total_stock > 0) {
            statusBadge = `<span class="badge bg-success-subtle text-success">متوفر (${p.total_stock})</span>`;
        } else {
            statusBadge = `<span class="badge bg-danger-subtle text-danger">نفذت الكمية</span>`;
        }

        // Image
        let imgHtml = p.main_image_url
            ? `<img src="${p.main_image_url}" class="rounded" style="width: 40px; height: 40px; object-fit: cover;">`
            : `<div class="rounded bg-light d-flex align-items-center justify-content-center text-muted" style="width: 40px; height: 40px;"><i class="fa-solid fa-image"></i></div>`;

        tr.innerHTML = `
            <td class="text-center">
                <input type="checkbox" class="form-check-input product-checkbox" 
                       value="${p.id}" ${isSelected ? 'checked' : ''} 
                       onchange="toggleProductSelection('${p.id}', this.checked)">
            </td>
            <td>
                <div class="d-flex align-items-center gap-3">
                    ${imgHtml}
                    <div>
                        <div class="fw-bold text-dark">${p.name}</div>
                        <div class="text-muted small">${p.slug || '-'}</div>
                    </div>
                </div>
            </td>
            <td>${p.total_stock || 0}</td>
            <td>${p.min_price || 0} ر.س</td>
            <td>${statusBadge}</td>
        `;
        tbody.appendChild(tr);
    });

    updateSelectAllCheckbox();
}

function toggleProductSelection(id, isChecked) {
    // If Editing, enforce single select
    if (currentEditingId && isChecked) {
        // Uncheck others in UI
        document.querySelectorAll('.product-checkbox').forEach(cb => {
            if (cb.value !== id) cb.checked = false;
        });
        selectedProductsMap.clear();
    }

    if (isChecked) {
        const product = currentProductsList.find(p => String(p.id) === String(id));
        if (product) selectedProductsMap.set(String(id), product);
    } else {
        selectedProductsMap.delete(String(id));
    }

    updateSelectAllCheckbox();
}

function updateSelectAllCheckbox() {
    const checkboxes = document.querySelectorAll('.product-checkbox');
    const checkedCount = [...checkboxes].filter(cb => cb.checked).length;
    document.getElementById('selectAllProducts').checked = checkboxes.length > 0 && checkedCount === checkboxes.length;
}

function toggleSelectAllProducts() {
    const isChecked = document.getElementById('selectAllProducts').checked;

    if (currentEditingId && isChecked) {
        alert('لا يمكن تحديد منتجات متعددة عند تعديل عنصر قائمة واحد.');
        document.getElementById('selectAllProducts').checked = false;
        return;
    }

    const checkboxes = document.querySelectorAll('.product-checkbox');
    checkboxes.forEach(cb => {
        cb.checked = isChecked;
        toggleProductSelection(cb.value, isChecked);
    });
}

async function confirmProductSelection() {
    if (selectedProductsMap.size === 0) {
        alert('يرجى اختيار منتج واحد على الأقل');
        return;
    }

    // Case 1: Edit Mode -> Must refer to single item
    if (currentEditingId) {
        if (selectedProductsMap.size > 1) {
            alert('يمكن اختيار منتج واحد فقط لهذا الرابط');
            return;
        }
        const product = selectedProductsMap.values().next().value;
        document.getElementById('selectedProductId').value = product.id;
        document.getElementById('selectedProductName').value = product.name;
        productSelectorModal.hide();
        return;
    }

    // Case 2: Add Mode
    // If single item selected, just fill the form (User allows to confirm/edit label)
    if (selectedProductsMap.size === 1) {
        const product = selectedProductsMap.values().next().value;
        document.getElementById('selectedProductId').value = product.id;
        document.getElementById('selectedProductName').value = product.name;

        // Auto-fill labels if empty
        if (!document.getElementById('itemLabelAr').value) {
            document.getElementById('itemLabelAr').value = product.name;
        }

        productSelectorModal.hide();
    }
    // If multiple items -> Bulk Add immediately
    else {
        if (!confirm(`سيتم إضافة ${selectedProductsMap.size} منتجات للقائمة مباشرة. هل أنت متأكد؟`)) return;

        productSelectorModal.hide();
        menuItemModal.hide(); // Close main modal too

        const promises = [];
        for (const product of selectedProductsMap.values()) {
            const payload = {
                label_ar: product.name,
                label_en: null,
                link_type: 'product',
                link_value: String(product.id),
                link_label: product.name,
                parent_id: null
            };

            promises.push(fetch('/api/settings/menu-items', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            }));
        }

        try {
            await Promise.all(promises);
            location.reload();
        } catch (e) {
            console.error(e);
            alert('حدث خطأ أثناء الإضافة الجماعية');
        }
    }
}


// --- Other Selectors ---

// Category Selector State
let selectedCategoriesMap = new Map();
let currentCategoriesList = [];

function openCategorySelector() {
    if (!categorySelectorModal) categorySelectorModal = new bootstrap.Modal(document.getElementById('categorySelectorModal'));
    categorySelectorModal.show();

    // If Edit Mode, ensure current selected is in map
    if (currentEditingId) {
        const currentId = document.getElementById('selectedCategoryId').value;
        const currentName = document.getElementById('selectedCategoryName').value;
        if (currentId && !selectedCategoriesMap.has(currentId)) {
            selectedCategoriesMap.clear();
            selectedCategoriesMap.set(currentId, { id: currentId, name: currentName });
        }
    }

    searchCategories();
}

async function searchCategories() {
    const query = document.getElementById('categorySearch').value;
    const tableBody = document.getElementById('categoryTableBody');
    const loader = document.getElementById('categoryLoader');
    const emptyState = document.getElementById('categoryEmpty');

    tableBody.innerHTML = '';
    loader.classList.remove('d-none');
    emptyState.classList.add('d-none');

    try {
        let url = '/catalog/api/categories/list?page_size=20';
        if (query) url += `&search=${encodeURIComponent(query)}`;

        const res = await fetch(url);
        const data = await res.json();

        currentCategoriesList = data.items || [];

        loader.classList.add('d-none');

        if (currentCategoriesList.length === 0) {
            emptyState.classList.remove('d-none');
            return;
        }

        renderCategoryTable(currentCategoriesList);

    } catch (error) {
        console.error('Error fetching categories:', error);
        loader.classList.add('d-none');
        tableBody.innerHTML = '<tr><td colspan="4" class="text-center text-danger">حدث خطأ أثناء تحميل التصنيفات</td></tr>';
    }
}

function renderCategoryTable(categories) {
    const tbody = document.getElementById('categoryTableBody');
    tbody.innerHTML = '';

    categories.forEach(c => {
        const tr = document.createElement('tr');
        const isSelected = selectedCategoriesMap.has(String(c.id));

        let imageHTML = c.image_url
            ? `<img src="${c.image_url}" class="rounded" style="width: 40px; height: 40px; object-fit: cover;">`
            : `<div class="rounded bg-light d-flex align-items-center justify-content-center text-muted" style="width: 40px; height: 40px;"><i class="fa-solid fa-folder"></i></div>`;

        let statusBadge = `<span class="badge bg-success-subtle text-success">نشط</span>`; // Assuming categories are active

        tr.innerHTML = `
            <td class="text-center">
                <input type="checkbox" class="form-check-input category-checkbox" 
                       value="${c.id}" ${isSelected ? 'checked' : ''} 
                       onchange="toggleCategorySelection('${c.id}', this.checked)">
            </td>
            <td>
                <div class="d-flex align-items-center gap-3">
                    ${imageHTML}
                    <div class="fw-bold text-dark">${c.name}</div>
                </div>
            </td>
            <td>${c.products_count || 0} منتج</td>
            <td>${statusBadge}</td>
        `;
        tbody.appendChild(tr);
    });

    updateSelectAllCategoriesCheckbox();
}

function toggleCategorySelection(id, isChecked) {
    // If Editing, enforce single select
    if (currentEditingId && isChecked) {
        document.querySelectorAll('.category-checkbox').forEach(cb => {
            if (cb.value !== id) cb.checked = false;
        });
        selectedCategoriesMap.clear();
    }

    if (isChecked) {
        const category = currentCategoriesList.find(c => String(c.id) === String(id));
        if (category) selectedCategoriesMap.set(String(id), category);
    } else {
        selectedCategoriesMap.delete(String(id));
    }

    updateSelectAllCategoriesCheckbox();
}

function updateSelectAllCategoriesCheckbox() {
    const checkboxes = document.querySelectorAll('.category-checkbox');
    const checkedCount = [...checkboxes].filter(cb => cb.checked).length;
    document.getElementById('selectAllCategories').checked = checkboxes.length > 0 && checkedCount === checkboxes.length;
}

function toggleSelectAllCategories() {
    const isChecked = document.getElementById('selectAllCategories').checked;

    if (currentEditingId && isChecked) {
        alert('لا يمكن تحديد تصنيفات متعددة عند تعديل عنصر قائمة واحد.');
        document.getElementById('selectAllCategories').checked = false;
        return;
    }

    const checkboxes = document.querySelectorAll('.category-checkbox');
    checkboxes.forEach(cb => {
        cb.checked = isChecked;
        toggleCategorySelection(cb.value, isChecked);
    });
}

async function confirmCategorySelection() {
    if (selectedCategoriesMap.size === 0) {
        alert('يرجى اختيار تصنيف واحد على الأقل');
        return;
    }

    // Case 1: Edit Mode -> Must refer to single item
    if (currentEditingId) {
        if (selectedCategoriesMap.size > 1) {
            alert('يمكن اختيار تصنيف واحد فقط لهذا الرابط');
            return;
        }
        const category = selectedCategoriesMap.values().next().value;
        document.getElementById('selectedCategoryId').value = category.id;
        document.getElementById('selectedCategoryName').value = category.name;
        categorySelectorModal.hide();
        return;
    }

    // Case 2: Add Mode
    // If single item selected
    if (selectedCategoriesMap.size === 1) {
        const category = selectedCategoriesMap.values().next().value;
        document.getElementById('selectedCategoryId').value = category.id;
        document.getElementById('selectedCategoryName').value = category.name;

        if (!document.getElementById('itemLabelAr').value) {
            document.getElementById('itemLabelAr').value = category.name;
        }

        categorySelectorModal.hide();
    }
    // If multiple items -> Bulk Add immediately
    else {
        if (!confirm(`سيتم إضافة ${selectedCategoriesMap.size} تصنيفات للقائمة مباشرة. هل أنت متأكد؟`)) return;

        categorySelectorModal.hide();
        menuItemModal.hide();

        const promises = [];
        for (const category of selectedCategoriesMap.values()) {
            const payload = {
                label_ar: category.name,
                label_en: null,
                link_type: 'category',
                link_value: String(category.id),
                link_label: category.name,
                parent_id: null
            };

            promises.push(fetch('/api/settings/menu-items', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            }));
        }

        try {
            await Promise.all(promises);
            location.reload();
        } catch (e) {
            console.error(e);
            alert('حدث خطأ أثناء الإضافة الجماعية');
        }
    }
}


// --- CRUD Operations ---

async function saveMenuItem() {
    const id = document.getElementById('itemId').value;
    const labelAr = document.getElementById('itemLabelAr').value;
    const labelEn = document.getElementById('itemLabelEn').value;
    const linkType = document.getElementById('itemLinkType').value;

    if (!labelAr || !linkType) {
        alert('يرجى ملء الحقول الإلزامية (التسمية ونوع الرابط)');
        return;
    }

    let linkValue = '';
    let linkLabel = '';

    switch (linkType) {
        case 'product':
            linkValue = document.getElementById('selectedProductId').value;
            linkLabel = document.getElementById('selectedProductName').value;
            break;
        case 'category':
            linkValue = document.getElementById('selectedCategoryId').value;
            linkLabel = document.getElementById('selectedCategoryName').value;
            break;
        case 'legal_page':
            linkValue = document.getElementById('selectedLegalPage').value;
            linkLabel = document.getElementById('selectedLegalPage').selectedOptions[0]?.text;
            break;
        case 'custom_page':
            linkValue = document.getElementById('selectedCustomPage').value;
            linkLabel = document.getElementById('selectedCustomPage').selectedOptions[0]?.text;
            break;
        case 'external':
            linkValue = document.getElementById('externalUrl').value;
            linkLabel = linkValue;
            if (!linkValue.startsWith('http')) {
                alert('الرابط الخارجي يجب أن يبدأ بـ http:// أو https://');
                return;
            }
            break;
    }

    const payload = {
        label_ar: labelAr,
        label_en: labelEn,
        link_type: linkType,
        link_value: linkValue,
        link_label: linkLabel
    };

    try {
        let url = '/api/settings/menu-items';
        let method = 'POST';

        if (id) {
            url += `/${id}`;
            method = 'PUT';
        }

        const response = await fetch(url, {
            method: method,
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        if (response.ok) {
            location.reload();
        } else {
            alert('حدث خطأ أثناء الحفظ');
        }
    } catch (error) {
        console.error('Error saving item:', error);
        alert('حدث خطأ غير متوقع');
    }
}

async function deleteMenuItem(id) {
    if (!confirm('هل أنت متأكد من حذف هذا العنصر؟')) return;

    try {
        const response = await fetch(`/api/settings/menu-items/${id}`, { method: 'DELETE' });
        if (response.ok) {
            document.querySelector(`.menu-item-card[data-id="${id}"]`).remove();
            checkEmptyState();
        } else {
            alert('حدث خطأ أثناء الحذف');
        }
    } catch (error) {
        console.error('Error deleting item:', error);
    }
}

async function editMenuItem(id) {
    currentEditingId = id;

    const response = await fetch('/api/settings/menu-items');
    const items = await response.json();
    const item = items.find(i => i.id === id);

    if (!item) return;

    document.getElementById('modalTitle').innerText = 'تعديل عنصر القائمة';
    document.getElementById('itemId').value = item.id;
    document.getElementById('itemLabelAr').value = item.label_ar;
    document.getElementById('itemLabelEn').value = item.label_en || '';

    const linkTypeSelect = document.getElementById('itemLinkType');
    linkTypeSelect.value = item.link_type;
    handleLinkTypeChange();

    resetDynamicFields();

    switch (item.link_type) {
        case 'product':
            document.getElementById('selectedProductId').value = item.link_value;
            document.getElementById('selectedProductName').value = item.link_label;
            selectedProductsMap.set(String(item.link_value), { id: item.link_value, name: item.link_label });
            break;
        case 'category':
            document.getElementById('selectedCategoryId').value = item.link_value;
            document.getElementById('selectedCategoryName').value = item.link_label;
            break;
        case 'legal_page':
            document.getElementById('selectedLegalPage').value = item.link_value;
            break;
        case 'custom_page':
            document.getElementById('selectedCustomPage').value = item.link_value;
            break;
        case 'external':
            document.getElementById('externalUrl').value = item.link_value;
            break;
    }

    if (!menuItemModal) menuItemModal = new bootstrap.Modal(document.getElementById('menuItemModal'));
    menuItemModal.show();
}


// --- Drag & Drop Reordering ---
function initDragAndDrop() {
    const list = document.getElementById('menuBuilderList');
    if (!list) return; // Guard against missing element

    let draggedItem = null;

    list.addEventListener('dragstart', (e) => {
        draggedItem = e.target;
        e.target.classList.add('dragging');
        setTimeout(() => e.target.style.display = 'none', 0);
    });

    list.addEventListener('dragend', async (e) => {
        e.target.style.display = 'flex';
        e.target.classList.remove('dragging');
        draggedItem = null;
        await saveReorder();
    });

    list.addEventListener('dragover', (e) => {
        e.preventDefault();
        const afterElement = getDragAfterElement(list, e.clientY);
        if (afterElement == null) {
            list.appendChild(draggedItem);
        } else {
            list.insertBefore(draggedItem, afterElement);
        }
    });
}

function getDragAfterElement(container, y) {
    const draggableElements = [...container.querySelectorAll('.menu-item-card:not(.dragging)')];

    return draggableElements.reduce((closest, child) => {
        const box = child.getBoundingClientRect();
        const offset = y - box.top - box.height / 2;
        if (offset < 0 && offset > closest.offset) {
            return { offset: offset, element: child };
        } else {
            return closest;
        }
    }, { offset: Number.NEGATIVE_INFINITY }).element;
}

async function saveReorder() {
    const items = [...document.querySelectorAll('.menu-item-card')].map((el, index) => ({
        id: parseInt(el.dataset.id),
        sort_order: index,
        parent_id: null
    }));

    try {
        await fetch('/api/settings/menu-items/reorder', {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ items })
        });
    } catch (error) {
        console.error('Reorder failed:', error);
    }
}

async function updateMenuToggles() {
    const payload = {
        menu_show_home: document.getElementById('toggleHome').checked,
        menu_show_all_products: document.getElementById('toggleProducts').checked,
        menu_show_all_categories: document.getElementById('toggleCategories').checked
    };

    try {
        await fetch('/api/settings/menu-toggles', {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
    } catch (error) {
        console.error('Toggle update failed:', error);
    }
}

async function loadLegalPages() {
    try {
        const res = await fetch('/api/settings/legal-pages');
        if (res.ok) {
            const pages = await res.json();
            const select = document.getElementById('selectedLegalPage');
            select.innerHTML = '<option value="" disabled selected>اختر الصفحة</option>';
            pages.forEach(page => {
                const option = document.createElement('option');
                option.value = page.slug;
                option.text = page.title_ar;
                select.appendChild(option);
            });
        }
    } catch (e) { console.error(e); }
}

function checkEmptyState() {
    const list = document.getElementById('menuBuilderList');
    if (!list) return;
    const emptyState = document.getElementById('emptyState');
    if (list.children.length === 0) {
        if (emptyState) emptyState.style.display = 'block';
    } else {
        if (emptyState) emptyState.style.display = 'none';
    }
}
