document.addEventListener('DOMContentLoaded', function () {
    initColorPickers();
    initTextSync();
    initSocialSync();
    initImageUploads();
    initSave();
});

// 1. Color Pickers
function initColorPickers() {
    const pairs = [
        { input: 'primaryColorInput', text: 'primaryColorText', var: '--primary-color' },
        { input: 'secondaryColorInput', text: 'secondaryColorText', var: '--secondary-color' }
    ];

    pairs.forEach(p => {
        const inputEl = document.getElementById(p.input);
        const textEl = document.getElementById(p.text);
        const previewHeader = document.getElementById('previewHeader');

        // Sync Input -> Text & Preview
        inputEl.addEventListener('input', (e) => {
            const color = e.target.value;
            textEl.value = color;
            updatePreviewColor(p.var, color);
        });

        // Sync Text -> Input & Preview
        textEl.addEventListener('input', (e) => {
            const color = e.target.value;
            if (/^#[0-9A-F]{6}$/i.test(color)) {
                inputEl.value = color;
                updatePreviewColor(p.var, color);
            }
        });
    });
}

function updatePreviewColor(varName, color) {
    // Navigate into the preview iframe or div
    // Since it's a div, we can just set style on the container or root
    const mockup = document.querySelector('.phone-mockup');
    mockup.style.setProperty(varName, color);

    // Specific overrides if needed
    if (varName === '--primary-color') {
        document.getElementById('previewHeader').style.backgroundColor = color;
        document.querySelectorAll('.phone-nav-item.active').forEach(el => el.style.color = color);
    }
}

// 2. Text Sync
function initTextSync() {
    const copyrightInput = document.getElementById('copyrightInput');
    const previewCopyright = document.getElementById('previewCopyright');

    if (copyrightInput && previewCopyright) {
        copyrightInput.addEventListener('input', (e) => {
            previewCopyright.textContent = e.target.value || 'جميع الحقوق محفوظة';
        });
    }
}

// 3. Social Sync
function initSocialSync() {
    const inputs = document.querySelectorAll('.social-link-input');

    inputs.forEach(input => {
        input.addEventListener('input', renderSocialIcons);
    });

    // Initial render
    renderSocialIcons();
}

function renderSocialIcons() {
    const container = document.getElementById('previewSocials');
    container.innerHTML = '';

    const platforms = ['instagram', 'twitter', 'tiktok', 'snapchat'];

    platforms.forEach(platform => {
        const input = document.querySelector(`input[data-platform="${platform}"]`);
        if (input && input.value.trim() !== '') {
            const icon = document.createElement('div');
            icon.className = 'phone-social-icon';
            // Map platforms to font-awesome classes
            let faClass = `fa-brands fa-${platform}`;
            if (platform === 'twitter') faClass = 'fa-brands fa-x-twitter';

            icon.innerHTML = `<i class="${faClass}"></i>`;
            container.appendChild(icon);
        }
    });
}

// 4. Image Uploads
function initImageUploads() {
    setupUploadZone('logo');
    setupUploadZone('favicon');
}

function setupUploadZone(type) {
    const zone = document.getElementById(`${type}UploadZone`);
    const input = document.getElementById(`${type}Input`);
    const hiddenUrl = document.getElementById(`${type}Url`);
    const preview = document.getElementById(`${type}Preview`);
    const pagePreview = document.getElementById(type === 'logo' ? 'previewLogo' : 'previewFavicon'); // Only logo has live preview on phone

    // Click to upload
    zone.addEventListener('click', (e) => {
        if (!e.target.closest('.icon-btn-sm')) {
            input.click();
        }
    });

    // Handle file selection
    input.addEventListener('change', async (e) => {
        if (e.target.files && e.target.files[0]) {
            await uploadFile(e.target.files[0], type, zone, hiddenUrl, preview, pagePreview);
        }
    });

    // Drag and drop support
    zone.addEventListener('dragover', (e) => {
        e.preventDefault();
        zone.style.borderColor = 'var(--primary-color)';
    });

    zone.addEventListener('dragleave', (e) => {
        e.preventDefault();
        zone.style.borderColor = '';
    });

    zone.addEventListener('drop', async (e) => {
        e.preventDefault();
        zone.style.borderColor = '';
        if (e.dataTransfer.files && e.dataTransfer.files[0]) {
            await uploadFile(e.dataTransfer.files[0], type, zone, hiddenUrl, preview, pagePreview);
        }
    });
}

async function uploadFile(file, type, zone, hiddenUrl, preview, pagePreview) {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('type', type);

    try {
        // Show loading state if needed
        zone.style.opacity = '0.5';

        const response = await fetch('/api/store/brand/upload', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) throw new Error('Upload failed');

        const data = await response.json();

        // Update UI
        hiddenUrl.value = data.url;
        preview.src = data.url;
        zone.classList.add('has-file');

        // Update Phone Preview if applicable
        if (pagePreview) {
            pagePreview.src = data.url;
        }

    } catch (error) {
        console.error('Error:', error);
        alert('حدث خطأ أثناء رفع الصورة');
    } finally {
        zone.style.opacity = '1';
    }
}

// Exposed globally for onclick
window.removeImage = function (type) {
    const zone = document.getElementById(`${type}UploadZone`);
    const hiddenUrl = document.getElementById(`${type}Url`);
    const preview = document.getElementById(`${type}Preview`);
    const pagePreview = document.getElementById(type === 'logo' ? 'previewLogo' : 'previewFavicon');
    const input = document.getElementById(`${type}Input`);

    hiddenUrl.value = '';
    preview.src = '';
    input.value = ''; // Reset file input
    zone.classList.remove('has-file');

    if (pagePreview) {
        pagePreview.src = '/static/images/placeholder.png'; // Fallback
    }

    event.stopPropagation(); // Prevent triggering upload click
};

// 5. Save Form
function initSave() {
    const btn = document.getElementById('saveBtn');
    const form = document.getElementById('identityForm');
    const msg = document.getElementById('saveMessage');

    form.addEventListener('submit', async (e) => {
        e.preventDefault();

        // Show loading
        const originalText = btn.innerHTML;
        btn.disabled = true;
        btn.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> جار الحفظ...';
        msg.classList.add('d-none');

        try {
            // Collect data
            const formData = new FormData(form);
            const data = Object.fromEntries(formData.entries());

            // Remove file inputs from data object (they are not needed for JSON)
            delete data['logoInput'];
            delete data['faviconInput'];

            const response = await fetch('/api/settings/store', {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(data)
            });

            if (!response.ok) throw new Error('Update failed');

            // Success
            msg.classList.remove('d-none');
            setTimeout(() => msg.classList.add('d-none'), 3000);

        } catch (error) {
            console.error('Error:', error);
            alert('حدث خطأ أثناء حفظ الإعدادات');
        } finally {
            btn.disabled = false;
            btn.innerHTML = originalText;
        }
    });
}
