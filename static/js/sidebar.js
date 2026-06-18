/**
 * Sidebar & Header Interactions
 * Enhanced with: scroll persistence, dropdown state persistence,
 * smooth animations, active state management, and RTL support.
 */
document.addEventListener('DOMContentLoaded', () => {
    const sidebar = document.querySelector('.sidebar');
    const sidebarScroll = document.querySelector('.sidebar-nav-scroll');
    const currentPath = window.location.pathname;

    // ─── Storage Keys ───
    const SCROLL_KEY = 'sidebar_scroll_pos';
    const MENUS_KEY = 'sidebar_open_menus';

    // ─── Helpers ───
    function getOpenMenus() {
        try { return JSON.parse(localStorage.getItem(MENUS_KEY) || '[]'); }
        catch { return []; }
    }
    function saveOpenMenus(ids) {
        localStorage.setItem(MENUS_KEY, JSON.stringify(ids));
    }

    // ═══════════════════════════════════════════
    // 1. Mobile Sidebar Toggle
    // ═══════════════════════════════════════════
    document.getElementById('openSidebar')?.addEventListener('click', () => {
        sidebar.classList.toggle('active');
    });
    document.getElementById('closeSidebar')?.addEventListener('click', () => {
        sidebar.classList.remove('active');
    });

    // ═══════════════════════════════════════════
    // 2. Scroll Position Persistence
    // ═══════════════════════════════════════════
    const scrollTarget = sidebarScroll || sidebar;

    // Save scroll position when a navigation link is clicked
    sidebar?.addEventListener('click', (e) => {
        const link = e.target.closest('a[href]');
        if (link && link.getAttribute('href') !== '#' && link.getAttribute('href') !== 'javascript:void(0)') {
            localStorage.setItem(SCROLL_KEY, scrollTarget.scrollTop.toString());
        }
    });

    // Restore scroll position
    requestAnimationFrame(() => {
        const savedPos = localStorage.getItem(SCROLL_KEY);
        if (savedPos && scrollTarget) {
            scrollTarget.scrollTop = parseInt(savedPos, 10);
        }
    });

    // ═══════════════════════════════════════════
    // 3. Active Link Detection (best-match)
    // ═══════════════════════════════════════════
    const allLinks = document.querySelectorAll('.sidebar-nav a[href]');
    let bestMatch = null;
    let bestMatchLength = 0;

    allLinks.forEach(link => {
        const href = link.getAttribute('href');
        if (href && href !== '#' && href !== 'javascript:void(0)') {
            if (currentPath === href || currentPath.startsWith(href + '/') || (href !== '/' && currentPath.startsWith(href))) {
                if (href.length > bestMatchLength) {
                    bestMatch = link;
                    bestMatchLength = href.length;
                }
            }
        }
    });

    // ═══════════════════════════════════════════
    // 4. Dropdown State Persistence & Restore
    // ═══════════════════════════════════════════
    let openMenus = getOpenMenus();

    // Helper: open a menu by element
    function openMenu(el) {
        if (!el) return;
        el.classList.add('open');
        // Set aria-expanded on toggle
        const toggle = el.querySelector(':scope > .nav-link.toggle-submenu, :scope > .nested-toggle');
        if (toggle) toggle.setAttribute('aria-expanded', 'true');
    }

    // Helper: close a menu by element
    function closeMenu(el) {
        if (!el) return;
        el.classList.remove('open');
        const toggle = el.querySelector(':scope > .nav-link.toggle-submenu, :scope > .nested-toggle');
        if (toggle) toggle.setAttribute('aria-expanded', 'false');
    }

    // Restore saved open menus
    openMenus.forEach(id => {
        const el = document.getElementById(id);
        if (el) openMenu(el);
    });

    // Apply active state to best match and auto-expand parents
    if (bestMatch) {
        bestMatch.classList.add('active');

        // Auto-expand nested submenu parent if applicable
        const nestedParent = bestMatch.closest('.has-nested-submenu');
        if (nestedParent) {
            openMenu(nestedParent);
            if (!openMenus.includes(nestedParent.id)) {
                openMenus.push(nestedParent.id);
            }
        }

        // Auto-expand top-level parent submenu
        const parentItem = bestMatch.closest('.nav-item.has-submenu');
        if (parentItem) {
            parentItem.classList.add('active-parent');
            if (!parentItem.classList.contains('open')) {
                openMenu(parentItem);
                if (!openMenus.includes(parentItem.id)) {
                    openMenus.push(parentItem.id);
                }
            }
            saveOpenMenus(openMenus);
        }

        // Auto-scroll active item into view (after a brief delay for DOM settling)
        setTimeout(() => {
            bestMatch.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        }, 350);
    }

    // ═══════════════════════════════════════════
    // 5. Submenu Toggle with Animation & Persistence
    // ═══════════════════════════════════════════
    document.querySelectorAll('.toggle-submenu').forEach(toggle => {
        toggle.addEventListener('click', (event) => {
            event.preventDefault();
            const parent = toggle.closest('.nav-item.has-submenu');
            if (!parent) return;
            const id = parent.id;

            if (parent.classList.contains('open')) {
                closeMenu(parent);
                openMenus = openMenus.filter(m => m !== id);
            } else {
                openMenu(parent);
                if (id && !openMenus.includes(id)) {
                    openMenus.push(id);
                }
            }
            saveOpenMenus(openMenus);
        });
    });

    // ═══════════════════════════════════════════
    // 6. Nested Submenu Toggle with Persistence
    // ═══════════════════════════════════════════
    window.toggleNested = function (event, id) {
        event.preventDefault();
        event.stopPropagation();
        const el = document.getElementById(id);
        if (!el) return;

        if (el.classList.contains('open')) {
            closeMenu(el);
            openMenus = openMenus.filter(m => m !== id);
        } else {
            openMenu(el);
            if (id && !openMenus.includes(id)) {
                openMenus.push(id);
            }
        }
        saveOpenMenus(openMenus);
    };

    // ═══════════════════════════════════════════
    // 7. Header Interactions (preserved as-is)
    // ═══════════════════════════════════════════
    window.toggleAccountPopover = function () {
        const popover = document.getElementById('accountPopover');
        if (popover.style.display === 'none') {
            popover.style.display = 'block';
        } else {
            popover.style.display = 'none';
        }
    };

    document.addEventListener('click', function (event) {
        const popover = document.getElementById('accountPopover');
        const btn = document.getElementById('accountBtn');
        if (popover && popover.style.display === 'block' && !popover.contains(event.target) && !btn.contains(event.target)) {
            popover.style.display = 'none';
        }
    });

    window.toggleLanguage = function () {
        notifier.showToast('Switching Language...', 'info');
    };
});
