// Application Client Logic & HTMX Helper Utilities

document.addEventListener('DOMContentLoaded', () => {
    // Active tab highlight handler
    document.body.addEventListener('htmx:afterOnLoad', (evt) => {
        const path = evt.detail.pathInfo.requestPath;
        updateActiveNavTab(path);
    });

    // Initial check
    updateActiveNavTab(window.location.pathname);
});

function updateActiveNavTab(path) {
    const tabs = document.querySelectorAll('.nav-tab');
    tabs.forEach(tab => {
        const tabPath = tab.getAttribute('hx-get');
        if (tabPath && path.includes(tabPath)) {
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

