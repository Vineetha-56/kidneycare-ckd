/**
 * User Authentication Handlers (Email & Password)
 */

document.addEventListener('DOMContentLoaded', () => {
    initLoginForm();
    initRegisterForm();
    initPasswordToggle();
});

function initPasswordToggle() {
    document.querySelectorAll('.password-toggle-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const input = btn.parentElement.querySelector('input');
            const icon = btn.querySelector('i');
            if (input.type === 'password') {
                input.type = 'text';
                icon.classList.remove('fa-eye');
                icon.classList.add('fa-eye-slash');
            } else {
                input.type = 'password';
                icon.classList.remove('fa-eye-slash');
                icon.classList.add('fa-eye');
            }
        });
    });
}

function initLoginForm() {
    const form = document.getElementById('login-form');
    if (!form) return;

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const emailInput = document.getElementById('login-email');
        const email = emailInput ? emailInput.value.trim() : '';
        const password = document.getElementById('login-password').value;

        if (!email || !password) {
            showToast('Validation Error', 'Please enter your email and password.', 'error');
            return;
        }

        const submitBtn = form.querySelector('button[type="submit"]');
        submitBtn.disabled = true;
        submitBtn.innerHTML = `<i class="fas fa-spinner fa-spin"></i> Signing in...`;

        try {
            const res = await fetch('/api/auth/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ email, password })
            });
            const data = await res.json();

            if (data.success) {
                showToast('Login Successful', `Welcome, ${data.user.email}!`, 'success');
                const urlParams = new URLSearchParams(window.location.search);
                const nextUrl = urlParams.get('next') || '/dashboard';
                setTimeout(() => {
                    window.location.href = nextUrl;
                }, 600);
            } else {
                showToast('Login Failed', data.error || 'Invalid email or password.', 'error');
            }
        } catch (err) {
            showToast('Connection Error', err.message, 'error');
        } finally {
            submitBtn.disabled = false;
            submitBtn.innerHTML = `<i class="fas fa-sign-in-alt"></i> Login`;
        }
    });
}

function initRegisterForm() {
    const form = document.getElementById('register-form');
    if (!form) return;

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const email = document.getElementById('reg-email').value.trim();
        const password = document.getElementById('reg-password').value;
        const confirmPassword = document.getElementById('reg-confirm-password').value;

        if (!email || !password) {
            showToast('Validation Error', 'Please enter your email and password.', 'error');
            return;
        }

        if (password !== confirmPassword) {
            showToast('Password Mismatch', 'Passwords do not match. Please re-enter.', 'error');
            return;
        }

        if (password.length < 4) {
            showToast('Weak Password', 'Password must be at least 4 characters.', 'error');
            return;
        }

        const submitBtn = form.querySelector('button[type="submit"]');
        submitBtn.disabled = true;
        submitBtn.innerHTML = `<i class="fas fa-spinner fa-spin"></i> Creating Account...`;

        try {
            const res = await fetch('/api/auth/register', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ email, password })
            });
            const data = await res.json();

            if (data.success) {
                showToast('Registration Successful', 'Account created! Redirecting to predictor...', 'success');
                setTimeout(() => {
                    window.location.href = '/predict';
                }, 700);
            } else {
                showToast('Registration Error', data.error || 'Could not register user.', 'error');
            }
        } catch (err) {
            showToast('Connection Error', err.message, 'error');
        } finally {
            submitBtn.disabled = false;
            submitBtn.innerHTML = `<i class="fas fa-check"></i> Sign Up`;
        }
    });
}
