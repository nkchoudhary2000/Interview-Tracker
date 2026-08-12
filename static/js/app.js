// Application Client Logic & HTMX Helper Utilities

window.tabCache = window.tabCache || {};

function clearTabCache() {
    window.tabCache = {};
}

function preloadAllTabs() {
    const mainTabs = ['/tracker', '/table', '/dashboard', '/tools', '/settings', '/data'];
    mainTabs.forEach(path => {
        if (!window.tabCache[path]) {
            fetch(path, { headers: { 'HX-Request': 'true' } })
                .then(res => {
                    if (res.ok) return res.text();
                    return null;
                })
                .then(html => {
                    if (html) window.tabCache[path] = html;
                })
                .catch(() => {});
        }
    });
}

document.addEventListener('DOMContentLoaded', () => {
    const currentPath = window.location.pathname === '/' ? '/tracker' : window.location.pathname;
    const contentEl = document.getElementById('content-container');
    if (contentEl && contentEl.innerHTML.trim()) {
        window.tabCache[currentPath] = contentEl.innerHTML;
    }

    // Instantly update active nav styling, URL bar, and switch content from cache on tab click
    document.querySelectorAll('.nav-tab').forEach(tab => {
        tab.addEventListener('click', (evt) => {
            const targetPath = tab.getAttribute('hx-get');
            if (targetPath) {
                // 1. Instant URL bar update (0ms)
                if (window.location.pathname !== targetPath) {
                    window.history.pushState({ path: targetPath }, '', targetPath);
                }

                // 2. Instant visual active state switch (0ms)
                updateActiveNavTab(targetPath);

                // 3. Instant content switch from cache (0ms) if available
                if (window.tabCache[targetPath] && contentEl) {
                    contentEl.innerHTML = window.tabCache[targetPath];
                }
            }
        });
    });

    // Handle browser Back / Forward buttons (popstate)
    window.addEventListener('popstate', (evt) => {
        const path = window.location.pathname === '/' ? '/tracker' : window.location.pathname;
        updateActiveNavTab(path);
        if (window.tabCache[path] && contentEl) {
            contentEl.innerHTML = window.tabCache[path];
        } else if (typeof htmx !== 'undefined') {
            htmx.ajax('GET', path, { target: '#content-container', swap: 'innerHTML' });
        }
    });

    // Update cache when HTMX swaps container content
    document.body.addEventListener('htmx:afterSwap', (evt) => {
        if (evt.detail.target && evt.detail.target.id === 'content-container') {
            const path = evt.detail.pathInfo?.requestPath;
            if (path) {
                window.tabCache[path] = evt.detail.target.innerHTML;
            }
        }
    });

    // Invalidate tab cache on POST/PUT/DELETE forms (data modifications)
    document.body.addEventListener('htmx:afterRequest', (evt) => {
        const verb = evt.detail.requestConfig?.verb?.toUpperCase();
        if (['POST', 'PUT', 'DELETE', 'PATCH'].includes(verb)) {
            clearTabCache();
            // Re-preload tabs in background
            setTimeout(preloadAllTabs, 300);
        }
    });

    // Initial nav highlight & background preload
    updateActiveNavTab(currentPath);
    preloadAllTabs();
});

function updateActiveNavTab(path) {
    const tabs = document.querySelectorAll('.nav-tab');
    tabs.forEach(tab => {
        const tabPath = tab.getAttribute('hx-get');
        if (tabPath && (path === tabPath || path.includes(tabPath))) {
            tab.classList.add('bg-indigo-600', 'text-white', 'shadow-md');
            tab.classList.remove('text-slate-400', 'hover:text-white', 'hover:bg-slate-800');
        } else {
            tab.classList.remove('bg-indigo-600', 'text-white', 'shadow-md');
            tab.classList.add('text-slate-400', 'hover:text-white', 'hover:bg-slate-800');
        }
    });
}

function openModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.remove('hidden');
        modal.classList.add('flex');
    }
}

function closeModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.add('hidden');
        modal.classList.remove('flex');
    }
}

function showToast(message, type = 'success') {
    const toastContainer = document.getElementById('toast-container');
    if (!toastContainer) return;

    const toast = document.createElement('div');
    const bgColor = type === 'success' ? 'bg-emerald-600' : 'bg-rose-600';
    toast.className = `${bgColor} text-white px-4 py-3 rounded-lg shadow-xl flex items-center justify-between space-x-3 mb-2 animate-fade-in transition-all duration-300`;
    toast.innerHTML = `
        <span class="text-sm font-medium">${message}</span>
        <button onclick="this.parentElement.remove()" class="text-white hover:text-slate-200">
            <i class="fas fa-times"></i>
        </button>
    `;
    toastContainer.appendChild(toast);
    setTimeout(() => {
        toast.remove();
    }, 4000);
}

function toggleAccordion(targetId, event) {
    if (event) {
        if (event.target.closest('button, select, input, textarea, a, form, label')) {
            return;
        }
    }
    const el = document.getElementById(targetId);
    if (el) {
        el.classList.toggle('hidden');
        if (event && event.currentTarget) {
            const chevron = event.currentTarget.querySelector('.accordion-chevron');
            if (chevron) {
                chevron.classList.toggle('rotate-180');
            }
        }
    }
}

