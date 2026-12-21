/**
 * KidneyCare Screening Portal - Dashboard Script
 */

let screeningSummaryChart = null;
let riskDoughnutChart = null;
let allPredictions = [];

document.addEventListener('DOMContentLoaded', () => {
    initCharts();
    loadDashboardMetrics();
    loadPredictionHistory();
    initTableFilters();
});

async function refreshDashboard() {
    await Promise.all([loadDashboardMetrics(), loadPredictionHistory()]);
    showToast('Updated', 'Dashboard screening records refreshed.', 'info');
}

async function loadDashboardMetrics() {
    try {
        const res = await fetch('/api/stats');
        const data = await res.json();
        if (!data.success) return;

        const dbStats = data.db_stats;
        animateValue('metric-total', 0, dbStats.total_predictions || 0, 500);
        animateValue('metric-ckd', 0, dbStats.ckd_positive || 0, 500);
        animateValue('metric-normal', 0, dbStats.ckd_negative || 0, 500);

        const avgProbElem = document.getElementById('metric-avg-risk');
        if (avgProbElem) {
            avgProbElem.textContent = `${dbStats.average_risk_probability ?? 0}%`;
        }

        if (riskDoughnutChart) {
            const dist = dbStats.risk_distribution || {};
            riskDoughnutChart.data.datasets[0].data = [
                dist['High Risk'] || 0,
                dist['Moderate Risk'] || 0,
                dist['Low Risk'] || 0
            ];
            riskDoughnutChart.update();
        }

        if (screeningSummaryChart) {
            screeningSummaryChart.data.datasets[0].data = [
                dbStats.ckd_positive || 0,
                dbStats.ckd_negative || 0
            ];
            screeningSummaryChart.data.datasets[1].data = [
                dbStats.avg_hemo_ckd || 0,
                dbStats.avg_hemo_normal || 0
            ];
            screeningSummaryChart.update();
        }
    } catch (err) {
        console.error('Failed to load dashboard stats:', err);
    }
}

function animateValue(id, start, end, duration) {
    const obj = document.getElementById(id);
    if (!obj) return;
    if (end === 0) {
        obj.textContent = '0';
        return;
    }
    let startTimestamp = null;
    const step = (timestamp) => {
        if (!startTimestamp) startTimestamp = timestamp;
        const progress = Math.min((timestamp - startTimestamp) / duration, 1);
        obj.textContent = Math.floor(progress * (end - start) + start);
        if (progress < 1) {
            window.requestAnimationFrame(step);
        } else {
            obj.textContent = end;
        }
    };
    window.requestAnimationFrame(step);
}

function initCharts() {
    const ctxSummary = document.getElementById('screeningSummaryChart');
    if (ctxSummary) {
        screeningSummaryChart = new Chart(ctxSummary, {
            type: 'bar',
            data: {
                labels: ['CKD Detected', 'CKD Not Detected'],
                datasets: [
                    {
                        label: 'Patient Count',
                        data: [0, 0],
                        backgroundColor: ['#ef4444', '#10b981'],
                        borderRadius: 6,
                        yAxisID: 'y'
                    },
                    {
                        label: 'Avg Hemoglobin (g/dL)',
                        data: [0, 0],
                        backgroundColor: ['#3b82f6', '#0d9488'],
                        borderRadius: 6,
                        yAxisID: 'y1'
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'top',
                        labels: { boxWidth: 12, font: { family: 'Plus Jakarta Sans', size: 11 } }
                    }
                },
                scales: {
                    y: {
                        type: 'linear',
                        position: 'left',
                        beginAtZero: true,
                        ticks: { precision: 0 },
                        title: { display: true, text: 'Patients' }
                    },
                    y1: {
                        type: 'linear',
                        position: 'right',
                        beginAtZero: true,
                        max: 20,
                        grid: { drawOnChartArea: false },
                        title: { display: true, text: 'Avg Hemoglobin (g/dL)' }
                    }
                }
            }
        });
    }

    const ctxRisk = document.getElementById('riskDoughnutChart');
    if (ctxRisk) {
        riskDoughnutChart = new Chart(ctxRisk, {
            type: 'doughnut',
            data: {
                labels: ['High Risk', 'Moderate Risk', 'Low Risk'],
                datasets: [{
                    data: [0, 0, 0],
                    backgroundColor: ['#ef4444', '#f59e0b', '#10b981'],
                    borderWidth: 2,
                    borderColor: '#ffffff'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { position: 'bottom', labels: { boxWidth: 10, font: { size: 11 } } }
                },
                cutout: '65%'
            }
        });
    }
}

async function loadPredictionHistory() {
    const tableBody = document.getElementById('prediction-table-body');
    if (!tableBody) return;

    try {
        const res = await fetch('/api/predictions?limit=50');
        const data = await res.json();
        if (!data.success) return;

        allPredictions = data.predictions || [];
        renderPredictionsTable(allPredictions);
    } catch (err) {
        console.error('Error fetching screening history:', err);
    }
}

function renderPredictionsTable(predictions) {
    const tableBody = document.getElementById('prediction-table-body');
    if (!tableBody) return;

    if (!predictions || predictions.length === 0) {
        tableBody.innerHTML = `
            <tr>
                <td colspan="8" style="text-align: center; padding: 2rem; color: #64748b;">
                    <i class="fas fa-folder-open" style="font-size: 1.8rem; margin-bottom: 0.5rem; display: block; opacity: 0.5;"></i>
                    No screening records found. Run a new evaluation to view history.
                </td>
            </tr>
        `;
        return;
    }

    tableBody.innerHTML = predictions.map(p => {
        const isCkd = p.ckd_prediction === 1;
        const prob = (parseFloat(p.ckd_probability) * 100).toFixed(1);
        const riskClass = p.risk_level === 'High Risk' ? 'danger' : (p.risk_level && p.risk_level.includes('Moderate') ? 'warning' : 'success');
        const badgeClass = isCkd ? 'badge-ckd' : 'badge-normal';

        return `
            <tr>
                <td><span style="font-family: monospace; font-weight: 700; color: #0f172a;">${escapeHtml(p.patient_id)}</span></td>
                <td>
                    <div style="font-weight: 700; color: #0f172a;">${escapeHtml(p.patient_name)}</div>
                    <div style="font-size: 0.75rem; color: #64748b;">${p.patient_age} Yrs / ${escapeHtml(p.patient_gender)}</div>
                </td>
                <td><b>${p.hemo}</b> g/dL</td>
                <td>${Number(p.sg).toFixed(3)}</td>
                <td>${String(p.htn).toLowerCase() === 'yes' ? '<span style="color: #ef4444; font-weight: 700;">Yes</span>' : '<span style="color: #10b981; font-weight: 700;">No</span>'}</td>
                <td>
                    <div style="font-weight: 700; font-size: 0.85rem;">${prob}%</div>
                    <div class="prob-bar-container">
                        <div class="prob-bar-fill ${riskClass}" style="width: ${prob}%;"></div>
                    </div>
                </td>
                <td><span class="badge ${badgeClass}"><i class="fas ${isCkd ? 'fa-exclamation-triangle' : 'fa-check'}"></i> ${isCkd ? 'CKD Detected' : 'CKD Not Detected'}</span></td>
                <td>
                    <div class="table-actions">
                        <button class="action-btn" title="View Screening Details" onclick="viewPredictionModal(${p.id})">
                            <i class="fas fa-eye"></i>
                        </button>
                        <a href="/api/reports/download/${p.id}" class="action-btn btn-dl" title="Download PDF Summary">
                            <i class="fas fa-file-pdf"></i>
                        </a>
                        <button class="action-btn btn-del" title="Delete Record" onclick="deletePrediction(${p.id})">
                            <i class="fas fa-trash-alt"></i>
                        </button>
                    </div>
                </td>
            </tr>
        `;
    }).join('');
}

function initTableFilters() {
    const searchInput = document.getElementById('table-search-input');
    const filterSelect = document.getElementById('table-risk-filter');

    if (searchInput) searchInput.addEventListener('input', applyFilters);
    if (filterSelect) filterSelect.addEventListener('change', applyFilters);
}

function applyFilters() {
    const query = (document.getElementById('table-search-input')?.value || '').toLowerCase().trim();
    const risk = document.getElementById('table-risk-filter')?.value || 'all';

    const filtered = allPredictions.filter(p => {
        const matchesQuery = !query ||
            String(p.patient_name).toLowerCase().includes(query) ||
            String(p.patient_id).toLowerCase().includes(query);

        const matchesRisk = risk === 'all' ||
            (risk === 'ckd' && p.ckd_prediction === 1) ||
            (risk === 'normal' && p.ckd_prediction === 0) ||
            String(p.risk_level || '').toLowerCase().includes(risk);

        return matchesQuery && matchesRisk;
    });

    renderPredictionsTable(filtered);
}

async function viewPredictionModal(predId) {
    const modal = document.getElementById('prediction-detail-modal');
    const modalContent = document.getElementById('modal-detail-content');
    if (!modal || !modalContent) return;

    modalContent.innerHTML = `<div style="text-align: center; padding: 2rem;"><i class="fas fa-spinner fa-spin fa-2x"></i></div>`;
    modal.classList.add('open');

    try {
        const res = await fetch(`/api/predictions/${predId}`);
        const data = await res.json();
        if (!data.success) return;

        const p = data.prediction;
        const prob = (parseFloat(p.ckd_probability) * 100).toFixed(1);
        const isCkd = p.ckd_prediction === 1;
        const factors = p.shap_contributions || {};
        const addl = p.additional_features || {};

        const factorLabels = {
            hemo: 'Hemoglobin',
            sg: 'Urine Specific Gravity',
            htn: 'Hypertension',
            sc: 'Serum Creatinine',
            bu: 'Blood Urea',
            al: 'Urine Albumin',
            su: 'Urine Sugar',
            bgr: 'Blood Glucose',
            bp: 'Blood Pressure',
            dm: 'Diabetes Mellitus',
            sod: 'Sodium',
            pot: 'Potassium',
            pe: 'Pedal Edema',
            ane: 'Anemia',
            age: 'Age'
        };

        const sortedFactors = Object.entries(factors)
            .sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]))
            .slice(0, 5);

        const factorsHtml = sortedFactors.length
            ? sortedFactors.map(([k, val]) => {
                const riskUp = Number(val) > 0;
                return `
                    <div style="display: flex; justify-content: space-between; padding: 0.45rem 0.75rem; background: ${riskUp ? '#fef2f2' : '#f0fdf4'}; border-radius: 6px;">
                        <span><b>${factorLabels[k] || k}</b></span>
                        <span style="font-weight: 700; color: ${riskUp ? '#ef4444' : '#10b981'};">
                            ${riskUp ? 'Increases Risk' : 'Within Healthy Range'}
                        </span>
                    </div>
                `;
            }).join('')
            : `<div style="color: #64748b;">Factor breakdown not recorded for this entry.</div>`;

        const extraItems = [];
        if (addl.sc) extraItems.push(`<div><span style="color:#64748b;">Serum Creatinine:</span> <b>${escapeHtml(addl.sc)} mg/dL</b></div>`);
        if (addl.bu) extraItems.push(`<div><span style="color:#64748b;">Blood Urea:</span> <b>${escapeHtml(addl.bu)} mg/dL</b></div>`);
        if (addl.bp) extraItems.push(`<div><span style="color:#64748b;">Blood Pressure:</span> <b>${escapeHtml(addl.bp)} mmHg</b></div>`);
        if (addl.bgr) extraItems.push(`<div><span style="color:#64748b;">Blood Glucose:</span> <b>${escapeHtml(addl.bgr)} mg/dL</b></div>`);
        if (addl.al !== undefined && addl.al !== '') extraItems.push(`<div><span style="color:#64748b;">Albumin:</span> <b>${escapeHtml(addl.al)}</b></div>`);
        if (addl.dm) extraItems.push(`<div><span style="color:#64748b;">Diabetes:</span> <b>${escapeHtml(addl.dm)}</b></div>`);

        modalContent.innerHTML = `
            <div style="margin-bottom: 1.25rem;">
                <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.5rem;">
                    <div>
                        <h3 style="font-size: 1.25rem; font-weight: 800; color: #0f172a;">${escapeHtml(p.patient_name)}</h3>
                        <p style="font-size: 0.85rem; color: #64748b;">ID: ${escapeHtml(p.patient_id)} | ${p.patient_age} Years | ${escapeHtml(p.patient_gender)}</p>
                    </div>
                    <span class="badge ${isCkd ? 'badge-ckd' : 'badge-normal'}" style="font-size: 0.85rem; padding: 0.4rem 0.8rem;">
                        ${isCkd ? 'CKD Detected' : 'CKD Not Detected'} (${prob}% Risk)
                    </span>
                </div>
            </div>

            <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 1rem; margin-bottom: 1.25rem;">
                <h4 style="font-size: 0.88rem; font-weight: 700; color: #1e3a5f; margin-bottom: 0.6rem;">Submitted Health Measurements</h4>
                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 0.65rem; font-size: 0.85rem;">
                    <div><span style="color: #64748b;">Hemoglobin:</span> <b>${p.hemo} g/dL</b></div>
                    <div><span style="color: #64748b;">Specific Gravity:</span> <b>${Number(p.sg).toFixed(3)}</b></div>
                    <div><span style="color: #64748b;">Hypertension:</span> <b>${String(p.htn).toLowerCase() === 'yes' ? 'Yes' : 'No'}</b></div>
                    ${extraItems.join('')}
                </div>
            </div>

            <h4 style="font-size: 0.88rem; font-weight: 700; color: #1e3a5f; margin-bottom: 0.5rem;">Key Parameters Influencing Result</h4>
            <div style="display: flex; flex-direction: column; gap: 0.4rem; font-size: 0.82rem; margin-bottom: 1.25rem;">
                ${factorsHtml}
            </div>

            <div style="background: #fffbeb; border-left: 3px solid #f59e0b; padding: 0.7rem 0.9rem; border-radius: 4px; font-size: 0.78rem; color: #78350f; margin-bottom: 1.25rem;">
                <b>Notice:</b> This screening output is for informational support only and is not a medical diagnosis. Please consult a qualified physician.
            </div>

            <div style="display: flex; justify-content: flex-end; gap: 0.75rem;">
                <a href="/api/reports/download/${p.id}" class="btn btn-primary btn-sm">
                    <i class="fas fa-file-pdf"></i> Download PDF Summary
                </a>
            </div>
        `;
    } catch (err) {
        modalContent.innerHTML = `<p style="color: #ef4444;">Failed to load details: ${escapeHtml(err.message)}</p>`;
    }
}

function closeModal() {
    const modal = document.getElementById('prediction-detail-modal');
    if (modal) modal.classList.remove('open');
}

async function deletePrediction(predId) {
    if (!confirm('Are you sure you want to remove this screening record?')) return;

    try {
        const res = await fetch(`/api/predictions/${predId}`, { method: 'DELETE' });
        const data = await res.json();
        if (data.success) {
            showToast('Record Removed', 'Patient screening record has been deleted.', 'success');
            loadDashboardMetrics();
            loadPredictionHistory();
        } else {
            showToast('Delete Failed', 'Could not delete record.', 'error');
        }
    } catch (err) {
        showToast('Error', err.message, 'error');
    }
}
