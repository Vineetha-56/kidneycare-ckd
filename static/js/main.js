/**
 * KidneyCare Screening Platform - Global Script
 */

document.addEventListener('DOMContentLoaded', () => {
    initNavigation();
    initAuthStatus();
});

function initNavigation() {
    const toggleBtn = document.querySelector('.nav-mobile-toggle');
    const navLinks = document.querySelector('.nav-links');
    if (toggleBtn && navLinks) {
        toggleBtn.addEventListener('click', () => {
            navLinks.classList.toggle('open');
            const icon = toggleBtn.querySelector('i');
            if (icon) {
                icon.classList.toggle('fa-bars');
                icon.classList.toggle('fa-times');
            }
        });
    }
}

async function initAuthStatus() {
    try {
        const res = await fetch('/api/auth/me');
        const data = await res.json();
        const navAuthContainer = document.getElementById('nav-auth-container');
        if (!navAuthContainer) return;

        if (data.authenticated) {
            const firstName = (data.user.full_name || data.user.username || 'User').split(' ')[0];
            navAuthContainer.innerHTML = `
                <div class="user-pill" style="display: flex; align-items: center; gap: 0.5rem; color: #fff; font-size: 0.85rem; background: rgba(255,255,255,0.1); padding: 0.35rem 0.85rem; border-radius: 9999px;">
                    <i class="fas fa-user-circle" style="color: var(--teal-400);"></i>
                    <span>${escapeHtml(firstName)}</span>
                    <a href="/api/auth/logout" title="Logout" style="color: #cbd5e1; margin-left: 0.35rem;"><i class="fas fa-sign-out-alt"></i></a>
                </div>
            `;
        } else {
            navAuthContainer.innerHTML = `
                <a href="/login" class="nav-link" style="padding: 0.4rem 0.8rem;">Login</a>
                <a href="/register" class="btn btn-sm btn-outline-white">Sign Up</a>
            `;
        }
    } catch (err) {
        console.warn('Auth check error:', err);
    }
}

function escapeHtml(str) {
    return String(str).replace(/[&<>"']/g, (m) => ({
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#39;'
    }[m]));
}

function showToast(title, message, type = 'info') {
    let container = document.getElementById('toast-container');
    if (!container) {
        container = document.createElement('div');
        container.id = 'toast-container';
        document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;

    const iconMap = {
        success: 'fa-check-circle',
        error: 'fa-exclamation-circle',
        warning: 'fa-exclamation-triangle',
        info: 'fa-info-circle'
    };

    toast.innerHTML = `
        <div class="toast-icon">
            <i class="fas ${iconMap[type] || 'fa-info-circle'}"></i>
        </div>
        <div class="toast-body">
            <h4>${escapeHtml(title)}</h4>
            <p>${escapeHtml(message)}</p>
        </div>
    `;

    container.appendChild(toast);

    setTimeout(() => {
        toast.style.animation = 'slideInRight 0.3s cubic-bezier(0.16, 1, 0.3, 1) reverse forwards';
        setTimeout(() => toast.remove(), 300);
    }, 4500);
}
