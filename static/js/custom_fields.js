const CustomFieldsManager = {
    modal: null,
    currentEntity: 'product',
    fields: [],

    init() {
        this.modal = new bootstrap.Modal(document.getElementById('fieldModal'));

        // Auto-load based on active tab or default
        const activeTab = document.querySelector('.nav-link.active');
        if (activeTab) {
            // Extract entity from onclick or id, but simplest is to trust the default 'product' 
            // or parse it. For now, let's just load the default.
            if (activeTab.id === 'categories-tab') this.currentEntity = 'category';
            if (activeTab.id === 'pages-tab') this.currentEntity = 'page';
        }
        this.loadData();
    },

    // Called when clicking tabs
    filter(entity) {
        this.currentEntity = entity;
        this.loadData();
    },

    async loadData() {
        const tbody = document.getElementById('fieldsTableBody');
        const loadingState = document.getElementById('loadingState');
        const emptyState = document.getElementById('emptyState');
        const table = document.getElementById('fieldsTable');

        if (loadingState) loadingState.display = 'block';
        if (table) table.style.display = 'none';
        if (emptyState) emptyState.style.display = 'none';
        tbody.innerHTML = '';

        try {
            // Assuming the API endpoint is /api/settings/custom-fields
            // We need to filter by entity_type if the API supports it, 
            // or filter client side if the API returns all.
            // Let's assume API supports filtering: ?entity_type=...
            const res = await axios.get('/api/settings/custom-fields', {
                params: { entity_type: this.currentEntity }
            });

            this.fields = res.data;

            if (loadingState) loadingState.style.display = 'none';

            if (this.fields.length === 0) {
                if (emptyState) emptyState.style.display = 'block';
                return;
            }

            if (table) table.style.display = 'table';
            this.renderFields();

        } catch (error) {
            console.error("Error loading fields:", error);
            if (loadingState) loadingState.style.display = 'none';
            // Optionally show error message in UI
        }
    },

    renderFields() {
        const tbody = document.getElementById('fieldsTableBody');
        tbody.innerHTML = '';

        this.fields.forEach(field => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td>
                    <strong>${field.label_ar}</strong>
                    <div class="text-muted small">${field.key || '-'}</div>
                </td>
                <td style="direction:ltr" class="text-muted">${field.key || '-'}</td>
                <td><span class="badge bg-light text-dark border">${field.field_type}</span></td>
                <td>
                    ${field.is_required ?
                    '<span class="badge bg-danger-subtle text-danger">مطلوب</span>' :
                    '<span class="badge bg-secondary-subtle text-secondary">اختياري</span>'}
                </td>
                <td>
                    <button class="btn btn-sm btn-outline-primary" onclick="CustomFieldsManager.edit(${field.id})">
                        <i class="fa-solid fa-pen"></i>
                    </button>
                    <button class="btn btn-sm btn-outline-danger" onclick="CustomFieldsManager.delete(${field.id})">
                        <i class="fa-solid fa-trash"></i>
                    </button>
                </td>
            `;
            tbody.appendChild(tr);
        });
    },

    // Open Step 1: Entity Selection (Handled by BS Toggle in HTML) or Direct Create
    openCreateModal(entityType = null) {
        // Close selection modal if open
        const selectModalEl = document.getElementById('entitySelectModal');
        const selectModal = bootstrap.Modal.getInstance(selectModalEl);
        if (selectModal) selectModal.hide();

        // Prepare Form Modal
        this.resetForm();

        // Set Entity
        const entity = entityType || this.currentEntity;
        document.getElementById('fieldEntity').value = entity;

        // UI Feedback
        const entityNames = {
            'product': 'المنتجات',
            'category': 'التصنيفات',
            'page': 'الصفحات الإضافية'
        };
        document.getElementById('entityTypeDisplay').innerText = `جاري إضافة حقل جديد لـ: ${entityNames[entity] || entity}`;

        // Show Form Modal
        const fieldModal = new bootstrap.Modal(document.getElementById('fieldModal'));
        fieldModal.show();
    },

    edit(id) {
        axios.get(`/api/settings/custom-fields/${id}`)
            .then(res => {
                const f = res.data;
                this.resetForm();
                document.getElementById('fieldId').value = f.id;
                document.getElementById('fieldName').value = f.label_ar;
                // document.getElementById('fieldKey').value = f.key; // Often key isn't editable, but checking requirements
                const keyInput = document.getElementById('fieldKey');
                if (keyInput) keyInput.value = f.key;

                document.getElementById('fieldType').value = f.field_type;
                document.getElementById('fieldRequired').checked = f.is_required;
                document.getElementById('fieldEntity').value = f.entity_type;

                // Hide or update entity display
                const entityNames = { 'product': 'المنتجات', 'category': 'التصنيفات', 'page': 'الصفحات' };
                document.getElementById('entityTypeDisplay').innerText = `تعديل حقل لـ: ${entityNames[f.entity_type] || f.entity_type}`;

                const modal = new bootstrap.Modal(document.getElementById('fieldModal'));
                modal.show();
            })
            .catch(err => console.error(err));
    },

    resetForm() {
        document.getElementById('fieldForm').reset();
        document.getElementById('fieldId').value = '';
    },

    async save() {
        const id = document.getElementById('fieldId').value;
        const data = {
            label_ar: document.getElementById('fieldName').value,
            key: document.getElementById('fieldKey').value,
            field_type: document.getElementById('fieldType').value,
            is_required: document.getElementById('fieldRequired').checked,
            entity_type: document.getElementById('fieldEntity').value,  // From hidden input
            label_en: document.getElementById('fieldName').value // Default EN to AR
        };

        try {
            if (id) {
                await axios.put(`/api/settings/custom-fields/${id}`, data);
            } else {
                await axios.post('/api/settings/custom-fields', data);
            }

            // Close modal
            const modalEl = document.getElementById('fieldModal');
            const modal = bootstrap.Modal.getInstance(modalEl);
            modal.hide();

            Swal.fire('تم الحفظ', 'تم حفظ الحقل بنجاح', 'success');

            // Refresh list (switch tab to match saved entity if needed)
            this.currentEntity = data.entity_type;

            // Sync Tabs UI if context changed
            document.querySelectorAll('.nav-link').forEach(b => b.classList.remove('active'));
            const activeTabMap = { 'product': 'products-tab', 'category': 'categories-tab', 'page': 'pages-tab' };
            if (activeTabMap[this.currentEntity]) {
                const tabBtn = document.getElementById(activeTabMap[this.currentEntity]);
                if (tabBtn) tabBtn.classList.add('active');
            }

            this.loadData(); // Corrected function name

        } catch (error) {
            console.error(error);
            let errorMsg = 'حدث خطأ أثناء الحفظ';
            if (error.response && error.response.data && error.response.data.detail) {
                if (typeof error.response.data.detail === 'string') {
                    errorMsg = error.response.data.detail;
                } else if (Array.isArray(error.response.data.detail)) {
                    // Pydantic validation error list
                    errorMsg = error.response.data.detail.map(e => `${e.loc.join('.')}: ${e.msg}`).join('<br>');
                } else if (typeof error.response.data.detail === 'object') {
                    errorMsg = JSON.stringify(error.response.data.detail);
                }
            }
            Swal.fire({
                title: 'خطأ',
                html: errorMsg,
                icon: 'error'
            });
        }
    },

    async delete(id) {
        const result = await Swal.fire({
            title: 'هل أنت متأكد؟',
            text: "سيتم حذف هذا الحقل وجميع القيم المرتبطة به!",
            icon: 'warning',
            showCancelButton: true,
            confirmButtonColor: '#d33',
            cancelButtonColor: '#3085d6',
            confirmButtonText: 'نعم، احذف',
            cancelButtonText: 'إلغاء'
        });

        if (result.isConfirmed) {
            try {
                await axios.delete(`/api/settings/custom-fields/${id}`);
                this.loadData();
                Swal.fire('تم الحذف', '', 'success');
            } catch (error) {
                console.error(error);
                Swal.fire('خطأ', 'لم يتم الحذف', 'error');
            }
        }
    }
};

document.addEventListener('DOMContentLoaded', () => {
    CustomFieldsManager.init();
});
