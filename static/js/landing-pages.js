/**
 * Landing Pages — Shared Utility (Toast notifications)
 * Used by both index.html and create.html
 */

const LPToast = {
    show(message, type = 'info') {
        const toast = document.getElementById('lpToast');
        if (!toast) return;

        const icons = {
            success: '<i class="fa-solid fa-check-circle"></i>',
            error: '<i class="fa-solid fa-exclamation-circle"></i>',
            info: '<i class="fa-solid fa-info-circle"></i>',
        };

        toast.className = `lp-toast ${type}`;
        toast.innerHTML = `${icons[type] || icons.info} ${message}`;

        // Force reflow before adding visible class
        void toast.offsetWidth;
        toast.classList.add('visible');

        setTimeout(() => {
            toast.classList.remove('visible');
        }, 3500);
    }
};
