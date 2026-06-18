/* ══════════════════════════════════════════════════════════════════════════
   Store Themes Page — JavaScript
   Components: ActionMenuManager, UploadModalController, ThemeActionsHandler
   ══════════════════════════════════════════════════════════════════════════ */

/* ── ActionMenuManager ─────────────────────────────────────────────────── */
class ActionMenuManager {
    constructor() {
        this.activeMenu = null;
        this._handleOutsideClick = this._handleOutsideClick.bind(this);
        document.addEventListener('click', this._handleOutsideClick);
    }

    toggleActionMenu(themeId) {
        const wrapper = document.querySelector(
            `.action-menu-wrapper[data-theme-id="${themeId}"]`
        );
        if (!wrapper) return;

        const dropdown = wrapper.querySelector('.action-dropdown');
        const isCurrentlyOpen = dropdown.classList.contains('open');

        this.closeAllMenus();

        if (!isCurrentlyOpen) {
            dropdown.classList.add('open');
            this.activeMenu = dropdown;
        }
    }

    closeAllMenus() {
        document.querySelectorAll('.action-dropdown.open').forEach(menu => {
            menu.classList.remove('open');
        });
        this.activeMenu = null;
    }

    _handleOutsideClick(event) {
        if (!this.activeMenu) return;
        const wrapper = event.target.closest('.action-menu-wrapper');
        if (!wrapper || !wrapper.contains(this.activeMenu)) {
            this.closeAllMenus();
        }
    }

    destroy() {
        document.removeEventListener('click', this._handleOutsideClick);
    }
}

/* ── UploadModalController ─────────────────────────────────────────────── */
class UploadModalController {
    constructor() {
        this.backdrop = document.getElementById('uploadModalBackdrop');
        this.dropZone = document.getElementById('uploadDropZone');
        this.fileInput = document.getElementById('uploadFileInput');
        this.filePreview = document.getElementById('filePreview');
        this.progressWrap = document.getElementById('uploadProgress');
        this.progressFill = document.getElementById('progressBarFill');
        this.progressText = document.getElementById('progressText');
        this.errorBox = document.getElementById('uploadError');
        this.nameInput = document.getElementById('uploadThemeName');
        this.descInput = document.getElementById('uploadThemeDesc');

        this.selectedFile = null;
        this.MAX_FILE_SIZE_MB = 50;

        if (this.dropZone) this._bindDropZoneEvents();
        if (this.backdrop) this._bindModalEvents();
    }

    /* ── Public API ──────────────────────────────────────────────────── */

    openUploadModal() {
        if (!this.backdrop) return;
        this.backdrop.classList.add('open');
        document.body.style.overflow = 'hidden';
    }

    closeUploadModal() {
        if (!this.backdrop) return;
        this.backdrop.classList.remove('open');
        document.body.style.overflow = '';
        this._resetModal();
    }

    /* ── Private: Event Bindings ─────────────────────────────────────── */

    _bindDropZoneEvents() {
        this.dropZone.addEventListener('dragover', e => this._handleDragOver(e));
        this.dropZone.addEventListener('dragleave', e => this._handleDragLeave(e));
        this.dropZone.addEventListener('drop', e => this._handleDrop(e));
        this.dropZone.addEventListener('click', () => this.fileInput?.click());

        this.fileInput?.addEventListener('change', () => {
            if (this.fileInput.files.length > 0) {
                this._processSelectedFile(this.fileInput.files[0]);
            }
        });
    }

    _bindModalEvents() {
        this.backdrop.addEventListener('click', e => {
            if (e.target === this.backdrop) this.closeUploadModal();
        });
        document.addEventListener('keydown', e => {
            if (e.key === 'Escape' && this.backdrop.classList.contains('open')) {
                this.closeUploadModal();
            }
        });
    }

    /* ── Private: Drag & Drop ────────────────────────────────────────── */

    _handleDragOver(event) {
        event.preventDefault();
        event.stopPropagation();
        this.dropZone.classList.add('drag-over');
    }

    _handleDragLeave(event) {
        event.preventDefault();
        event.stopPropagation();
        this.dropZone.classList.remove('drag-over');
    }

    _handleDrop(event) {
        event.preventDefault();
        event.stopPropagation();
        this.dropZone.classList.remove('drag-over');

        const files = event.dataTransfer?.files;
        if (files && files.length > 0) {
            this._processSelectedFile(files[0]);
        }
    }

    /* ── Private: File Processing ────────────────────────────────────── */

    _processSelectedFile(file) {
        this._hideError();
        const validation = this.validateZipFile(file);

        if (!validation.valid) {
            this._showError(validation.message);
            return;
        }

        this.selectedFile = file;
        this._showFilePreview(file);
    }

    validateZipFile(file) {
        const allowedTypes = [
            'application/zip',
            'application/x-zip-compressed',
            'application/x-zip',
        ];
        const isZip = allowedTypes.includes(file.type) ||
            file.name.toLowerCase().endsWith('.zip');

        if (!isZip) {
            return { valid: false, message: 'يُسمح فقط بملفات ZIP. الرجاء اختيار ملف بامتداد .zip' };
        }

        const maxBytes = this.MAX_FILE_SIZE_MB * 1024 * 1024;
        if (file.size > maxBytes) {
            return {
                valid: false,
                message: `حجم الملف يتجاوز الحد المسموح (${this.MAX_FILE_SIZE_MB} ميغابايت). حجم الملف: ${(file.size / 1024 / 1024).toFixed(1)} MB`,
            };
        }

        return { valid: true };
    }

    _showFilePreview(file) {
        if (!this.filePreview) return;
        const nameEl = this.filePreview.querySelector('.file-preview-name');
        const sizeEl = this.filePreview.querySelector('.file-preview-size');

        if (nameEl) nameEl.textContent = file.name;
        if (sizeEl) sizeEl.textContent = this._formatFileSize(file.size);

        this.filePreview.classList.add('visible');
        this.dropZone.style.display = 'none';
    }

    removeSelectedFile() {
        this.selectedFile = null;
        if (this.fileInput) this.fileInput.value = '';
        if (this.filePreview) this.filePreview.classList.remove('visible');
        if (this.dropZone) this.dropZone.style.display = '';
        this._hideProgress();
    }

    /* ── Public: Upload ──────────────────────────────────────────────── */

    async uploadThemeFile() {
        if (!this.selectedFile) {
            this._showError('الرجاء اختيار ملف أولاً');
            return;
        }

        const themeName = this.nameInput?.value.trim();
        if (!themeName) {
            this._showError('الرجاء إدخال اسم الثيم');
            return;
        }

        this._showProgress();

        const formData = new FormData();
        formData.append('file', this.selectedFile);
        formData.append('name', themeName);
        formData.append('description', this.descInput?.value.trim() || '');

        try {
            await this._simulateUpload();
            themeToast.show('تم رفع الثيم بنجاح!', 'success');
            this.closeUploadModal();
        } catch (err) {
            this._showError('حدث خطأ أثناء رفع الملف. حاول مرة أخرى.');
            this._hideProgress();
        }
    }

    /**
     * Simulates upload progress since we don't have a real API endpoint yet.
     * Replace with actual XHR/fetch when backend is ready.
     */
    _simulateUpload() {
        return new Promise((resolve) => {
            let progress = 0;
            const interval = setInterval(() => {
                progress += Math.random() * 15 + 5;
                if (progress >= 100) {
                    progress = 100;
                    clearInterval(interval);
                    this._updateProgress(100);
                    setTimeout(resolve, 400);
                }
                this._updateProgress(Math.min(progress, 100));
            }, 200);
        });
    }

    /* ── Private: UI Helpers ─────────────────────────────────────────── */

    _showProgress() {
        if (this.progressWrap) this.progressWrap.classList.add('visible');
        this._updateProgress(0);
    }

    _hideProgress() {
        if (this.progressWrap) this.progressWrap.classList.remove('visible');
    }

    _updateProgress(pct) {
        const rounded = Math.round(pct);
        if (this.progressFill) this.progressFill.style.width = `${rounded}%`;
        if (this.progressText) this.progressText.textContent = `${rounded}%`;
    }

    _showError(message) {
        if (!this.errorBox) return;
        this.errorBox.querySelector('span').textContent = message;
        this.errorBox.classList.add('visible');
    }

    _hideError() {
        if (this.errorBox) this.errorBox.classList.remove('visible');
    }

    _resetModal() {
        this.removeSelectedFile();
        this._hideError();
        this._hideProgress();
        if (this.nameInput) this.nameInput.value = '';
        if (this.descInput) this.descInput.value = '';
    }

    _formatFileSize(bytes) {
        if (bytes < 1024) return bytes + ' B';
        if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
        return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
    }
}

/* ── ThemeActionsHandler ───────────────────────────────────────────────── */
class ThemeActionsHandler {
    constructor(actionMenuManager) {
        this.actionMenuManager = actionMenuManager;
        this.storeUrl = window.STORE_PREVIEW_URL || 'https://mystore.com';
    }

    handleThemePublish(themeId) {
        this.actionMenuManager.closeAllMenus();
        if (confirm('هل تريد تفعيل هذا الثيم؟ سيتم استبدال الثيم الحالي.')) {
            themeToast.show('جاري تفعيل الثيم...', 'info');
            // Simulate API call
            setTimeout(() => {
                themeToast.show('تم تفعيل الثيم بنجاح! جاري إعادة تحميل الصفحة...', 'success');
                setTimeout(() => location.reload(), 1200);
            }, 800);
        }
    }

    handleThemePreview(themeId) {
        this.actionMenuManager.closeAllMenus();
        const previewUrl = `${this.storeUrl}?preview_theme=${themeId}`;
        window.open(previewUrl, '_blank');
    }

    handleThemeCustomize(themeId) {
        this.actionMenuManager.closeAllMenus();
        window.open(`/store/themes/editor/${themeId}`, '_blank');
    }

    handleThemeRename(themeId) {
        this.actionMenuManager.closeAllMenus();
        this._openRenameModal(themeId);
    }

    handleThemeDuplicate(themeId) {
        this.actionMenuManager.closeAllMenus();
        themeToast.show('جاري نسخ الثيم...', 'info');
        // Simulate API
        setTimeout(() => {
            themeToast.show('تم نسخ الثيم بنجاح!', 'success');
            setTimeout(() => location.reload(), 1000);
        }, 600);
    }

    handleThemeDelete(themeId) {
        this.actionMenuManager.closeAllMenus();
        if (confirm('هل أنت متأكد من حذف هذا الثيم؟ لا يمكن التراجع عن هذا الإجراء.')) {
            themeToast.show('جاري حذف الثيم...', 'info');
            // Simulate API
            setTimeout(() => {
                const card = document.querySelector(`.theme-card[data-theme-id="${themeId}"]`);
                if (card) {
                    card.style.transition = 'all 0.4s ease';
                    card.style.opacity = '0';
                    card.style.transform = 'scale(0.9)';
                    setTimeout(() => card.remove(), 400);
                }
                themeToast.show('تم حذف الثيم بنجاح', 'success');
            }, 600);
        }
    }

    /* ── Rename Modal ────────────────────────────────────────────────── */

    _openRenameModal(themeId) {
        const backdrop = document.getElementById('renameModalBackdrop');
        const input = document.getElementById('renameInput');
        const saveBtn = document.getElementById('renameSaveBtn');
        if (!backdrop || !input) return;

        const card = document.querySelector(`.theme-card[data-theme-id="${themeId}"]`);
        const currentName = card?.querySelector('.theme-card-name')?.textContent || '';

        input.value = currentName;
        backdrop.classList.add('open');
        document.body.style.overflow = 'hidden';
        setTimeout(() => input.focus(), 200);

        const handleSave = () => {
            const newName = input.value.trim();
            if (!newName) return;

            const nameEl = card?.querySelector('.theme-card-name');
            if (nameEl) nameEl.textContent = newName;

            themeToast.show('تم إعادة تسمية الثيم بنجاح', 'success');
            closeRenameModal();
        };

        const closeRenameModal = () => {
            backdrop.classList.remove('open');
            document.body.style.overflow = '';
            saveBtn.removeEventListener('click', handleSave);
        };

        saveBtn.addEventListener('click', handleSave);
        backdrop.addEventListener('click', e => {
            if (e.target === backdrop) closeRenameModal();
        }, { once: true });
    }
}

/* ── Toast Notification Helper ─────────────────────────────────────────── */
class ThemeToast {
    constructor() {
        this.container = null;
        this._createContainer();
    }

    _createContainer() {
        this.container = document.createElement('div');
        this.container.className = 'theme-toast';
        document.body.appendChild(this.container);
    }

    show(message, type = 'info') {
        this.container.className = `theme-toast ${type}`;
        this.container.innerHTML = `<i class="fa-solid ${this._iconForType(type)}"></i> ${message}`;

        // Trigger reflow for transition
        void this.container.offsetWidth;
        this.container.classList.add('visible');

        clearTimeout(this._timeout);
        this._timeout = setTimeout(() => {
            this.container.classList.remove('visible');
        }, 3000);
    }

    _iconForType(type) {
        switch (type) {
            case 'success': return 'fa-check-circle';
            case 'error': return 'fa-times-circle';
            default: return 'fa-info-circle';
        }
    }
}

/* ── Initialization ────────────────────────────────────────────────────── */
let actionMenuManager, uploadController, themeActions, themeToast;

document.addEventListener('DOMContentLoaded', () => {
    themeToast = new ThemeToast();
    actionMenuManager = new ActionMenuManager();
    uploadController = new UploadModalController();
    themeActions = new ThemeActionsHandler(actionMenuManager);

    // Expose to inline handlers
    window.themeActions = themeActions;
    window.actionMenuManager = actionMenuManager;
    window.uploadController = uploadController;
});
