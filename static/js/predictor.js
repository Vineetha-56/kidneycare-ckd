/**
 * KidneyCare Screening Portal - Predictor Integration Script
 */

let factorChart = null;

document.addEventListener('DOMContentLoaded', () => {
    initPresets();
    initAccordion();
    initPredictorForm();
});

function initPresets() {
    const presets = {
        healthy: {
            name: "Ananya Deshmukh",
            age: 34,
            gender: "Female",
            hemo: 15.6,
            sc: 0.8,
            bu: 22,
            bgr: 95,
            sg: "1.025",
            al: "0",
            bp: 75,
            htn: "no",
            dm: "no",
            sod: 140,
            pot: 4.2,
            su: "0",
            pe: "no",
            ane: "no"
        },
        borderline: {
            name: "Suresh Pillai",
            age: 50,
            gender: "Male",
            hemo: 12.2,
            sc: 1.1,
            bu: 34,
            bgr: 115,
            sg: "1.020",
            al: "0",
            bp: 80,
            htn: "no",
            dm: "no",
            sod: 138,
            pot: 4.5,
            su: "0",
            pe: "no",
            ane: "no"
        },
        ckd: {
            name: "Harishankar V.",
            age: 62,
            gender: "Male",
            hemo: 7.2,
            sc: 3.9,
            bu: 68,
            bgr: 180,
            sg: "1.010",
            al: "3",
            bp: 95,
            htn: "yes",
            dm: "yes",
            sod: 132,
            pot: 5.4,
            su: "2",
            pe: "yes",
            ane: "yes"
        }
    };

    document.querySelectorAll('.btn-preset').forEach(btn => {
        btn.addEventListener('click', () => {
            const presetKey = btn.getAttribute('data-preset');
            const form = document.getElementById('ckd-prediction-form');
            if (!form) return;

            if (presetKey === 'reset') {
                form.reset();
                showToast('Form Cleared', 'All clinical inputs have been reset.', 'info');
                return;
            }

            const data = presets[presetKey];
            if (!data) return;

            document.getElementById('patient_name').value = data.name;
            document.getElementById('patient_age').value = data.age;
            document.getElementById('patient_gender').value = data.gender;
            document.getElementById('hemo').value = data.hemo;
            document.getElementById('sc').value = data.sc;
            document.getElementById('bu').value = data.bu;
            document.getElementById('bgr').value = data.bgr;
            document.getElementById('sg').value = data.sg;
            document.getElementById('al').value = data.al;
            document.getElementById('bp').value = data.bp;
            document.getElementById('htn').value = data.htn;
            document.getElementById('dm').value = data.dm;

            const optionalKeys = ['sod', 'pot', 'su', 'pe', 'ane'];
            optionalKeys.forEach(k => {
                const el = document.getElementById(k);
                if (el && data[k] !== undefined) el.value = data[k];
            });

            showToast('Sample Loaded', `${btn.textContent.trim()} values populated.`, 'success');
        });
    });
}

function initAccordion() {
    const toggle = document.querySelector('.accordion-toggle');
    const content = document.querySelector('.accordion-content');
    if (toggle && content) {
        toggle.addEventListener('click', () => {
            content.classList.toggle('open');
            const icon = toggle.querySelector('i.fa-chevron-down, i.fa-chevron-up');
            if (icon) {
                icon.classList.toggle('fa-chevron-down');
                icon.classList.toggle('fa-chevron-up');
            }
        });
    }
}

function validateNumberField(id, label, min, max, required = true) {
    const el = document.getElementById(id);
    if (!el) return null;
    const raw = el.value.trim();
    if (raw === '') {
        if (required) throw new Error(`${label} is required.`);
        return null;
    }
    const num = Number(raw);
    if (Number.isNaN(num) || num < min || num > max) {
        throw new Error(`${label} must be between ${min} and ${max}.`);
    }
    return num;
}

function initPredictorForm() {
    const form = document.getElementById('ckd-prediction-form');
    if (!form) return;

    form.addEventListener('submit', async (e) => {
        e.preventDefault();

        let payload;
        try {
            const patientName = document.getElementById('patient_name').value.trim();
            if (!patientName) throw new Error('Patient Name is required.');

            const age = validateNumberField('patient_age', 'Age', 1, 120, true);
            const hemo = validateNumberField('hemo', 'Hemoglobin (g/dL)', 2.5, 22.0, true);
            const sc = validateNumberField('sc', 'Serum Creatinine (mg/dL)', 0.2, 80.0, true);
            const bu = validateNumberField('bu', 'Blood Urea (mg/dL)', 1.0, 450.0, true);
            const bgr = validateNumberField('bgr', 'Blood Glucose (mg/dL)', 20.0, 600.0, true);
            const sg = validateNumberField('sg', 'Urine Specific Gravity', 1.000, 1.035, true);
            const al = validateNumberField('al', 'Urine Albumin', 0, 5, true);
            const bp = validateNumberField('bp', 'Blood Pressure (mmHg)', 40, 220, true);

            const htn = document.getElementById('htn').value;
            const dm = document.getElementById('dm').value;
            if (!htn || !dm) throw new Error('Hypertension and Diabetes status are required.');

            payload = {
                patient_name: patientName,
                patient_id: document.getElementById('patient_id').value.trim(),
                patient_age: Math.round(age),
                age: Math.round(age),
                patient_gender: document.getElementById('patient_gender').value,
                hemo,
                sc,
                bu,
                bgr,
                sg,
                al,
                bp,
                htn,
                dm,
                notes: document.getElementById('clinical_notes')?.value.trim() || ''
            };

            const sod = validateNumberField('sod', 'Sodium (mEq/L)', 4, 175, false);
            const pot = validateNumberField('pot', 'Potassium (mEq/L)', 2.0, 50.0, false);
            const su = validateNumberField('su', 'Urine Sugar', 0, 5, false);
            const pe = document.getElementById('pe').value;
            const ane = document.getElementById('ane').value;

            if (sod !== null) payload.sod = sod;
            if (pot !== null) payload.pot = pot;
            if (su !== null) payload.su = su;
            if (pe) payload.pe = pe;
            if (ane) payload.ane = ane;
        } catch (validationErr) {
            showToast('Invalid Input', validationErr.message, 'error');
            return;
        }

        const submitBtn = document.getElementById('btn-submit-predict');
        const origBtnHtml = submitBtn.innerHTML;
        submitBtn.disabled = true;
        submitBtn.innerHTML = `<i class="fas fa-spinner fa-spin"></i> Evaluating Parameters...`;

        try {
            const res = await fetch('/api/predict', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            const data = await res.json();
            if (!res.ok || !data.success) {
                if (res.status === 401) {
                    showToast('Sign In Required', data.error || 'Please sign in first.', 'warning');
                    setTimeout(() => { window.location.href = '/login?next=/predict'; }, 1000);
                    return;
                }
                showToast('Evaluation Error', data.error || 'Unable to process screening request.', 'error');
                return;
            }

            displayPredictionResult(data);
            showToast('Screening Complete', `Result: ${data.result.prediction_label}`, 'success');
        } catch (err) {
            showToast('Connection Error', 'Could not reach the screening service. Please try again.', 'error');
        } finally {
            submitBtn.disabled = false;
            submitBtn.innerHTML = origBtnHtml;
        }
    });
}

function displayPredictionResult(data) {
    const res = data.result;
    const isCkd = res.prediction === 1;
    const probCkd = res.probability_ckd_percent;

    document.getElementById('result-empty-state').style.display = 'none';
    const resultCard = document.getElementById('prediction-result-card');
    resultCard.classList.add('visible');

    const header = document.getElementById('result-card-header');
    header.className = 'result-card-header';
    if (res.risk_color === 'danger') {
        header.classList.add('ckd');
    } else if (res.risk_color === 'warning') {
        header.classList.add('warning');
    } else {
        header.classList.add('normal');
    }

    document.getElementById('result-status-title').textContent = res.prediction_label;
    document.getElementById('result-risk-badge').textContent = `${res.risk_level.toUpperCase()}`;
    document.getElementById('gauge-pct').textContent = `${probCkd}%`;
    document.getElementById('gauge-lbl').textContent = 'CKD RISK';
    document.getElementById('result-risk-tier-text').textContent =
        `Risk Level: ${res.risk_level} (based on submitted laboratory measurements).`;

    const descElem = document.getElementById('result-clinical-desc');
    if (isCkd) {
        descElem.innerHTML = `
            <div style="background: #fef2f2; border-left: 4px solid #ef4444; padding: 0.85rem; border-radius: 4px; margin-bottom: 0.75rem;">
                <b style="color: #b91c1c;">Screening Finding: CKD Detected</b> (Estimated risk probability: <b>${probCkd}%</b>).
            </div>
            <p style="font-size: 0.85rem; color: #475569; line-height: 1.5; margin: 0;">
                The patient's submitted clinical values show patterns commonly associated with reduced kidney function.
                Prompt review with a qualified doctor or nephrologist for confirmatory blood and urine testing is recommended.
            </p>
        `;
    } else {
        descElem.innerHTML = `
            <div style="background: #f0fdf4; border-left: 4px solid #10b981; padding: 0.85rem; border-radius: 4px; margin-bottom: 0.75rem;">
                <b style="color: #047857;">Screening Finding: CKD Not Detected</b> (Estimated risk probability: <b>${probCkd}%</b>).
            </div>
            <p style="font-size: 0.85rem; color: #475569; line-height: 1.5; margin: 0;">
                The submitted laboratory measurements are largely consistent with normal kidney function.
                Maintain healthy hydration, blood pressure control, and regular routine checkups.
            </p>
        `;
    }

    if (res.disclaimer) {
        document.getElementById('result-disclaimer-text').textContent = res.disclaimer;
    }

    const dlBtn = document.getElementById('btn-download-pdf');
    if (dlBtn && data.report_url) {
        dlBtn.href = data.report_url;
        dlBtn.style.display = 'inline-flex';
    } else if (dlBtn) {
        dlBtn.style.display = 'none';
    }

    const insights = (res.explainability && res.explainability.insights) ? res.explainability.insights : [];
    renderFactorChart(insights);
    renderFactorInsights(insights);

    if (window.innerWidth <= 992) {
        resultCard.scrollIntoView({ behavior: 'smooth' });
    }
}

function renderFactorChart(insights) {
    const ctx = document.getElementById('shapWaterfallChart');
    if (!ctx) return;

    if (factorChart) {
        factorChart.destroy();
    }

    if (!insights || insights.length === 0) {
        return;
    }

    const labels = insights.map(item => item.label);
    const values = insights.map(item => item.contribution);
    const bgColors = values.map(v => v >= 0 ? 'rgba(239, 68, 68, 0.85)' : 'rgba(16, 185, 129, 0.85)');
    const borderColors = values.map(v => v >= 0 ? '#b91c1c' : '#047857');

    factorChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Relative Influence',
                data: values,
                backgroundColor: bgColors,
                borderColor: borderColors,
                borderWidth: 1,
                borderRadius: 4
            }]
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    callbacks: {
                        label: (context) => {
                            const val = context.raw;
                            return val > 0 ? 'Increases estimated CKD risk' : 'Supports healthy kidney range';
                        }
                    }
                }
            },
            scales: {
                x: {
                    grid: { color: '#e2e8f0' },
                    ticks: { display: false }
                },
                y: {
                    grid: { display: false }
                }
            }
        }
    });
}

function renderFactorInsights(insights) {
    const container = document.getElementById('shap-insights-list');
    if (!container) return;

    if (!insights || insights.length === 0) {
        container.innerHTML = `<li class="shap-insight-item">All submitted parameters were evaluated together.</li>`;
        return;
    }

    container.innerHTML = insights.map(item => {
        const isRisk = item.direction === 'risk';
        const icon = isRisk ? 'fa-arrow-up' : 'fa-arrow-down';
        return `
            <li class="shap-insight-item ${isRisk ? 'risk' : 'protective'}">
                <i class="fas ${icon}" style="color: ${isRisk ? '#ef4444' : '#10b981'}; font-size: 0.9rem;"></i>
                <span>${escapeHtml(item.summary)}</span>
            </li>
        `;
    }).join('');
}
