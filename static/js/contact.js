/**
 * Contact & Clinical Inquiry Form Handler
 */

document.addEventListener('DOMContentLoaded', () => {
    const contactForm = document.getElementById('contact-form');
    if (!contactForm) return;

    contactForm.addEventListener('submit', async (e) => {
        e.preventDefault();

        const name = document.getElementById('contact-name').value.trim();
        const email = document.getElementById('contact-email').value.trim();
        const org = document.getElementById('contact-org').value.trim();
        const subject = document.getElementById('contact-subject').value.trim();
        const message = document.getElementById('contact-message').value.trim();

        if (!name || !email || !subject || !message) {
            showToast('Validation Error', 'Please complete all required fields.', 'error');
            return;
        }

        const submitBtn = contactForm.querySelector('button[type="submit"]');
        submitBtn.disabled = true;
        submitBtn.innerHTML = `<i class="fas fa-spinner fa-spin"></i> Sending Message...`;

        try {
            const res = await fetch('/api/contact', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name, email, organization: org, subject, message })
            });
            const data = await res.json();

            if (data.success) {
                showToast('Message Sent', 'Thank you! Your inquiry has been forwarded to the CKD Research Team.', 'success');
                contactForm.reset();
            } else {
                showToast('Submission Failed', data.error || 'Could not send message.', 'error');
            }
        } catch (err) {
            showToast('Connection Error', err.message, 'error');
        } finally {
            submitBtn.disabled = false;
            submitBtn.innerHTML = `<i class="fas fa-paper-plane"></i> Send Clinical Inquiry`;
        }
    });
});
