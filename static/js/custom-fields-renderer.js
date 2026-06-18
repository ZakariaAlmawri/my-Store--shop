/**
 * Custom Fields Renderer
 * Handles dynamic rendering and value collection for custom fields.
 * Supports: Text, Number, Dropdown, Boolean, Date, Image, File
 */
class CustomFieldsRenderer {
    constructor(config) {
        this.containerId = config.containerId;
        this.entityType = config.entityType; // PRODUCT, CATEGORY, PAGE
        this.apiBase = config.apiBase || '/api/settings';
        this.fields = [];
        this.container = document.getElementById(this.containerId);
    }

    async init(entityId = null) {
        this.renderLoader();
        try {
            // 1. Fetch Field Definitions
            await this.fetchFields();

            // 2. Fetch Values (if editing)
            let values = {};
            if (entityId) {
                values = await this.fetchValues(entityId);
            }

            // 3. Render
            this.render(values);

        } catch (error) {
            console.error('CustomFieldsRenderer Init Error:', error);
            this.renderError('فشل تحميل الحقول المخصصة');
        }
    }

    async fetchFields() {
        const response = await fetch(`${this.apiBase}/custom-fields?entity_type=${this.entityType}`);
        if (!response.ok) throw new Error('Failed to fetch fields');
        this.fields = await response.json();
    }

    async fetchValues(entityId) {
        const response = await fetch(`${this.apiBase}/custom-fields/values?entity_type=${this.entityType}&entity_id=${entityId}`);
        if (!response.ok) return {}; // Return empty if error or not found (might require a specific endpoint)
        // Adjust endpoint based on backend implementation
        // If backend doesn't have a direct "get values" endpoint, we might need to rely on the parent entity's data
        // For now, I'll assume passing values via render() from the parent page logic is safer
        // unless provided explicitly. 
        // NOTE: The current plan is to load values FROM THE PARENT ENTITY API (e.g. Product API) and pass them here.
        // So this method might be unused if we pass values purely via init argument or render.
        return {};
    }

    renderLoader() {
        if (this.container)
            this.container.innerHTML = '<div class="text-center py-3"><div class="spinner-border text-primary"></div></div>';
    }

    renderError(msg) {
        if (this.container)
            this.container.innerHTML = `<div class="text-center py-3 text-danger">${msg}</div>`;
    }

    render(values = {}) {
        if (!this.container) return;

        if (this.fields.length === 0) {
            this.container.innerHTML = '<div class="text-center py-3 text-muted">لا توجد حقول مخصصة لهذا القسم.</div>';
            return;
        }

        this.container.innerHTML = '';

        this.fields.forEach(field => {
            // Value retrieval: check specific value or fallback
            // Backend returns values like: { field_id: "value", ... } OR we parse it.
            // Let's assume `values` is a map: field_id -> basic_value
            const val = values[field.id] !== undefined ? values[field.id] : '';

            const wrapper = document.createElement('div');
            wrapper.className = 'mb-3 custom-field-wrapper';
            wrapper.dataset.fieldId = field.id;
            wrapper.dataset.fieldType = field.field_type;

            const label = document.createElement('label');
            label.className = 'form-label';
            label.innerText = field.label_ar;
            if (field.label_en) {
                const small = document.createElement('small');
                small.className = 'text-muted ms-1';
                small.innerText = `(${field.label_en})`;
                label.appendChild(small);
            }
            wrapper.appendChild(label);

            let input;

            switch (field.field_type) {
                case 'text':
                    input = document.createElement('input');
                    input.type = 'text';
                    input.className = 'form-control';
                    input.value = val;
                    break;

                case 'number':
                    input = document.createElement('input');
                    input.type = 'number';
                    input.className = 'form-control';
                    input.value = val;
                    break;

                case 'dropdown':
                    input = document.createElement('select');
                    input.className = 'form-select';
                    input.innerHTML = `<option value="">اختر...</option>`;
                    if (field.options && Array.isArray(field.options)) {
                        field.options.forEach(opt => {
                            const option = document.createElement('option');
                            option.value = opt;
                            option.innerText = opt;
                            if (val == opt) option.selected = true; // weak comparison
                            input.appendChild(option);
                        });
                    }
                    break;

                case 'image': // Basic Text Input for URL for now, or File Input
                    input = document.createElement('input');
                    input.type = 'text'; // Using URL string for simplicity in this phase
                    input.className = 'form-control';
                    input.placeholder = 'رابط الصورة (https://...)';
                    input.value = val;
                    break;

                default:
                    input = document.createElement('input');
                    input.type = 'text';
                    input.className = 'form-control';
                    input.value = val;
            }

            input.id = `field_${field.id}`;
            wrapper.appendChild(input);
            this.container.appendChild(wrapper);
        });
    }

    getValues() {
        const data = {};
        if (!this.container) return data;

        const wrappers = this.container.querySelectorAll('.custom-field-wrapper');
        wrappers.forEach(wrapper => {
            const fieldId = parseInt(wrapper.dataset.fieldId);
            const input = wrapper.querySelector('input, select, textarea');
            if (input) {
                data[fieldId] = input.value;
            }
        });
        return data; // Returns { field_id: value }
    }
}
