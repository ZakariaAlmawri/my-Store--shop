/**
 * حصاد — Loyalty Dashboard JS
 * Handles: tabs, chart, simulator, channels, rules CRUD, config save
 */

// ============================================================
//  Global State
// ============================================================
let currentConfig = {};
let earningChannels = { web: true, app: true, pos: false };
let currentExpiryDays = 365;
let pointsChart = null;

// ============================================================
//  Init
// ============================================================
document.addEventListener('DOMContentLoaded', async () => {
    await loadConfig();
    await loadStats();
    await loadTopCustomers();
    await loadRedemptionRules();
    initExpiryChips();
});

// ============================================================
//  Tab Switching
// ============================================================
function switchTab(tabName) {
    // Hide all panes
    document.querySelectorAll('.tab-pane').forEach(p => p.classList.remove('active'));
    document.querySelectorAll('.hasad-tab').forEach(t => t.classList.remove('active'));

    // Show target
    document.getElementById(`tab-${tabName}`).classList.add('active');
    document.querySelector(`.hasad-tab[data-tab="${tabName}"]`).classList.add('active');
}

// ============================================================
//  Config
// ============================================================
async function loadConfig() {
    try {
        const res = await fetch('/api/loyalty/config');
        currentConfig = await res.json();

        // Sync UI
        document.getElementById('pointsPerRiyalInput').value = currentConfig.points_per_riyal;
        document.getElementById('pointsSlider').value = currentConfig.points_per_riyal;
        document.getElementById('minRedemptionInput').value = currentConfig.redemption_min_points;
        document.getElementById('expiryDaysInput').value = currentConfig.points_expiry_days || 0;
        currentExpiryDays = currentConfig.points_expiry_days || 0;

        earningChannels = currentConfig.earning_channels || { web: true, app: true, pos: false };

        // Sync channel cards
        document.querySelectorAll('.channel-card').forEach(card => {
            const ch = card.dataset.channel;
            if (earningChannels[ch]) {
                card.classList.add('active');
                card.querySelector('.channel-status').textContent = '✓ مفعّل';
            } else {
                card.classList.remove('active');
                card.querySelector('.channel-status').textContent = 'معطّل';
            }
        });

        // Content fields
        document.getElementById('contentTitleAr').value = currentConfig.content_title_ar || '';
        document.getElementById('contentTitleEn').value = currentConfig.content_title_en || '';
        document.getElementById('contentBodyAr').value = currentConfig.content_body_ar || '';
        document.getElementById('contentBodyEn').value = currentConfig.content_body_en || '';

        updateSimulator();
    } catch (e) {
        console.error('Failed to load config:', e);
    }
}

async function toggleProgram(isActive) {
    try {
        await fetch('/api/loyalty/config', {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ is_active: isActive })
        });

        const badge = document.getElementById('statusBadge');
        const text = document.getElementById('statusText');
        if (isActive) {
            badge.className = 'hasad-badge active';
            badge.querySelector('i').className = 'fa-solid fa-circle-check';
            text.textContent = 'مفعّل';
        } else {
            badge.className = 'hasad-badge inactive';
            badge.querySelector('i').className = 'fa-solid fa-circle-xmark';
            text.textContent = 'معطّل';
        }
    } catch (e) {
        console.error('Toggle failed:', e);
    }
}

// ============================================================
//  Stats & Charts
// ============================================================
async function loadStats() {
    try {
        const res = await fetch('/api/loyalty/stats');
        const stats = await res.json();

        // Animate numbers
        animateValue('statMembers', stats.total_members);
        animateValue('statEarnedToday', stats.points_earned_today);
        animateValue('statRedeemed', stats.total_points_redeemed);
        document.getElementById('statSavings').textContent =
            stats.total_savings.toLocaleString('ar-SA') + ' ر.س';

        // Render Chart
        renderChart(stats.chart_labels, stats.chart_earned, stats.chart_redeemed);
    } catch (e) {
        console.error('Failed to load stats:', e);
        document.getElementById('statMembers').textContent = '0';
        document.getElementById('statEarnedToday').textContent = '0';
        document.getElementById('statRedeemed').textContent = '0';
        document.getElementById('statSavings').textContent = '0 ر.س';
    }
}

function animateValue(elementId, endValue) {
    const el = document.getElementById(elementId);
    const duration = 1000;
    const start = 0;
    const startTime = performance.now();

    function update(currentTime) {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3); // ease-out cubic
        const current = Math.floor(start + (endValue - start) * eased);
        el.textContent = current.toLocaleString('ar-SA');
        if (progress < 1) requestAnimationFrame(update);
    }
    requestAnimationFrame(update);
}

function renderChart(labels, earned, redeemed) {
    const ctx = document.getElementById('pointsChart').getContext('2d');

    if (pointsChart) pointsChart.destroy();

    const gradientEarned = ctx.createLinearGradient(0, 0, 0, 280);
    gradientEarned.addColorStop(0, 'rgba(124, 58, 237, 0.3)');
    gradientEarned.addColorStop(1, 'rgba(124, 58, 237, 0.02)');

    const gradientRedeemed = ctx.createLinearGradient(0, 0, 0, 280);
    gradientRedeemed.addColorStop(0, 'rgba(16, 185, 129, 0.25)');
    gradientRedeemed.addColorStop(1, 'rgba(16, 185, 129, 0.02)');

    pointsChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'النقاط المكتسبة',
                    data: earned,
                    borderColor: '#7c3aed',
                    backgroundColor: gradientEarned,
                    borderWidth: 3,
                    fill: true,
                    tension: 0.4,
                    pointRadius: 5,
                    pointBackgroundColor: '#7c3aed',
                    pointBorderColor: '#fff',
                    pointBorderWidth: 2,
                    pointHoverRadius: 8
                },
                {
                    label: 'النقاط المستبدلة',
                    data: redeemed,
                    borderColor: '#10b981',
                    backgroundColor: gradientRedeemed,
                    borderWidth: 3,
                    fill: true,
                    tension: 0.4,
                    pointRadius: 5,
                    pointBackgroundColor: '#10b981',
                    pointBorderColor: '#fff',
                    pointBorderWidth: 2,
                    pointHoverRadius: 8
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    position: 'top',
                    align: 'start',
                    labels: {
                        usePointStyle: true,
                        pointStyle: 'circle',
                        padding: 20,
                        font: { size: 13, weight: '600' }
                    }
                },
                tooltip: {
                    backgroundColor: '#1a202c',
                    titleFont: { size: 14, weight: '700' },
                    bodyFont: { size: 13 },
                    padding: 12,
                    cornerRadius: 10,
                    displayColors: true
                }
            },
            scales: {
                x: {
                    grid: { display: false },
                    ticks: { font: { size: 12, weight: '500' } }
                },
                y: {
                    beginAtZero: true,
                    grid: { color: 'rgba(0,0,0,0.04)' },
                    ticks: { font: { size: 12 } }
                }
            }
        }
    });
}

// ============================================================
//  Top Customers
// ============================================================
async function loadTopCustomers() {
    try {
        const res = await fetch('/api/loyalty/top-customers');
        const customers = await res.json();
        const container = document.getElementById('leaderboardList');

        if (customers.length === 0) {
            container.innerHTML = `
                <div class="text-center text-muted py-4">
                    <i class="fa-solid fa-trophy fa-2x mb-2" style="opacity:0.3"></i>
                    <p class="mb-0">لا يوجد أعضاء بعد</p>
                </div>`;
            return;
        }

        container.innerHTML = customers.map((c, i) => {
            const rankClass = i < 3 ? `rank-${i + 1}` : 'rank-default';
            return `
                <div class="leaderboard-item">
                    <div class="leaderboard-rank ${rankClass}">${i + 1}</div>
                    <div class="flex-grow-1">
                        <div class="leaderboard-name">${c.name}</div>
                        <div class="small text-muted">${c.total_orders} طلب</div>
                    </div>
                    <div class="leaderboard-points">
                        <i class="fa-solid fa-gem me-1" style="font-size:0.7rem"></i>
                        ${c.points.toLocaleString('ar-SA')}
                    </div>
                </div>`;
        }).join('');
    } catch (e) {
        console.error('Failed to load top customers:', e);
    }
}

// ============================================================
//  Live Simulator
// ============================================================
function updateSimulator() {
    const rate = parseFloat(document.getElementById('pointsPerRiyalInput').value) || 0;
    const amount = parseFloat(document.getElementById('simAmount').value) || 0;
    const result = Math.floor(amount * rate);
    document.getElementById('simResult').textContent = result.toLocaleString('ar-SA');
    document.getElementById('pointsSlider').value = rate;
}

function syncSlider(value) {
    document.getElementById('pointsPerRiyalInput').value = value;
    updateSimulator();
}

// ============================================================
//  Channel Toggle
// ============================================================
function toggleChannel(card, channel) {
    card.classList.toggle('active');
    const isActive = card.classList.contains('active');
    earningChannels[channel] = isActive;
    card.querySelector('.channel-status').textContent = isActive ? '✓ مفعّل' : 'معطّل';
}

// ============================================================
//  Expiry
// ============================================================
function initExpiryChips() {
    const days = currentExpiryDays;
    document.querySelectorAll('.expiry-chip').forEach(chip => {
        const chipDays = parseInt(chip.dataset.days);
        if (chipDays === days) chip.classList.add('active');
    });
}

function setExpiry(days, chipEl) {
    document.querySelectorAll('.expiry-chip').forEach(c => c.classList.remove('active'));
    chipEl.classList.add('active');
    currentExpiryDays = days;
    document.getElementById('expiryDaysInput').value = days;
}

function customExpiry(value) {
    currentExpiryDays = parseInt(value) || 0;
    document.querySelectorAll('.expiry-chip').forEach(c => {
        const d = parseInt(c.dataset.days);
        if (d === currentExpiryDays) c.classList.add('active');
        else c.classList.remove('active');
    });
}

// ============================================================
//  Redemption Rules CRUD
// ============================================================
async function loadRedemptionRules() {
    try {
        const res = await fetch('/api/loyalty/redemption-rules');
        const rules = await res.json();
        renderRulesTable(rules);
    } catch (e) {
        console.error('Failed to load rules:', e);
    }
}

function renderRulesTable(rules) {
    const container = document.getElementById('rulesTableContainer');

    if (rules.length === 0) {
        container.innerHTML = `
            <div class="text-center text-muted py-4 border rounded-3" style="background:#fafafa">
                <i class="fa-solid fa-layer-group fa-2x mb-2" style="opacity:0.3"></i>
                <p class="mb-0">لا توجد قواعد استبدال بعد</p>
                <p class="small">أضف قاعدة لتحديد كيف يستبدل العملاء نقاطهم</p>
            </div>`;
        return;
    }

    let html = `
        <table class="rules-table">
            <thead>
                <tr>
                    <th>الاسم</th>
                    <th>النقاط المطلوبة</th>
                    <th>قيمة الخصم</th>
                    <th>النوع</th>
                    <th>الحالة</th>
                    <th></th>
                </tr>
            </thead>
            <tbody>`;

    rules.forEach(rule => {
        const typeLabel = rule.discount_type === 'fixed_amount' ? 'مبلغ ثابت' : 'نسبة مئوية';
        const valueSuffix = rule.discount_type === 'fixed_amount' ? ' ر.س' : '%';
        const statusColor = rule.is_active ? 'var(--hasad-accent)' : '#9ca3af';
        const statusText = rule.is_active ? 'مفعّل' : 'معطّل';

        html += `
            <tr>
                <td class="fw-bold">${rule.name_ar}</td>
                <td><i class="fa-solid fa-gem me-1" style="color:var(--hasad-primary);font-size:0.75rem"></i> ${rule.points_required.toLocaleString()}</td>
                <td class="fw-bold" style="color: var(--hasad-accent)">${rule.discount_value}${valueSuffix}</td>
                <td class="small">${typeLabel}</td>
                <td><span style="color:${statusColor}; font-weight:600;"><i class="fa-solid fa-circle" style="font-size:0.5rem; vertical-align:middle; margin-left:4px;"></i> ${statusText}</span></td>
                <td>
                    <button class="btn btn-sm btn-outline-danger" onclick="deleteRule(${rule.id})" title="حذف">
                        <i class="fa-solid fa-trash-can"></i>
                    </button>
                </td>
            </tr>`;
    });

    html += '</tbody></table>';
    container.innerHTML = html;
}

function showAddRuleForm() {
    document.getElementById('addRuleForm').style.display = 'block';
    document.getElementById('newRuleName').focus();
}

function hideAddRuleForm() {
    document.getElementById('addRuleForm').style.display = 'none';
}

async function createRule() {
    const data = {
        name_ar: document.getElementById('newRuleName').value || 'مكافأة',
        points_required: parseInt(document.getElementById('newRulePoints').value) || 100,
        discount_value: parseFloat(document.getElementById('newRuleValue').value) || 10,
        discount_type: document.getElementById('newRuleType').value
    };

    try {
        const res = await fetch('/api/loyalty/redemption-rules', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });

        if (res.ok) {
            hideAddRuleForm();
            // Clear fields
            document.getElementById('newRuleName').value = '';
            document.getElementById('newRulePoints').value = '';
            document.getElementById('newRuleValue').value = '';
            await loadRedemptionRules();
        } else {
            const err = await res.json();
            alert('خطأ: ' + (err.detail || 'فشل إنشاء القاعدة'));
        }
    } catch (e) {
        console.error(e);
        alert('حدث خطأ أثناء الحفظ');
    }
}

async function deleteRule(ruleId) {
    if (!confirm('هل أنت متأكد من حذف هذه القاعدة؟')) return;

    try {
        await fetch(`/api/loyalty/redemption-rules/${ruleId}`, { method: 'DELETE' });
        await loadRedemptionRules();
    } catch (e) {
        console.error(e);
        alert('حدث خطأ أثناء الحذف');
    }
}

// ============================================================
//  Save All Settings (Rules Tab)
// ============================================================
async function saveAllSettings() {
    const data = {
        points_per_riyal: parseFloat(document.getElementById('pointsPerRiyalInput').value) || 1,
        earning_channels: earningChannels,
        redemption_min_points: parseInt(document.getElementById('minRedemptionInput').value) || 0,
        points_expiry_days: currentExpiryDays
    };

    try {
        const res = await fetch('/api/loyalty/config', {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });

        if (res.ok) {
            showToast('تم حفظ الإعدادات بنجاح ✓');
        } else {
            const err = await res.json();
            alert('خطأ: ' + (err.detail || 'فشل الحفظ'));
        }
    } catch (e) {
        console.error(e);
        alert('حدث خطأ أثناء الحفظ');
    }
}

// ============================================================
//  Save Content (Content Tab)
// ============================================================
async function saveContent() {
    const data = {
        content_title_ar: document.getElementById('contentTitleAr').value,
        content_title_en: document.getElementById('contentTitleEn').value,
        content_body_ar: document.getElementById('contentBodyAr').value,
        content_body_en: document.getElementById('contentBodyEn').value
    };

    try {
        const res = await fetch('/api/loyalty/config', {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });

        if (res.ok) {
            showToast('تم حفظ المحتوى بنجاح ✓');
        } else {
            const err = await res.json();
            alert('خطأ: ' + (err.detail || 'فشل الحفظ'));
        }
    } catch (e) {
        console.error(e);
        alert('حدث خطأ أثناء الحفظ');
    }
}

// ============================================================
//  Toast Notification
// ============================================================
function showToast(message) {
    // Create toast if not exists
    let toast = document.getElementById('hasadToast');
    if (!toast) {
        toast = document.createElement('div');
        toast.id = 'hasadToast';
        toast.style.cssText = `
            position: fixed;
            bottom: 30px;
            left: 50%;
            transform: translateX(-50%) translateY(100px);
            background: linear-gradient(135deg, #7c3aed, #a855f7);
            color: white;
            padding: 14px 28px;
            border-radius: 12px;
            font-weight: 700;
            font-size: 0.95rem;
            box-shadow: 0 8px 32px rgba(124,58,237,0.3);
            z-index: 9999;
            transition: transform 0.4s cubic-bezier(0.4, 0, 0.2, 1);
        `;
        document.body.appendChild(toast);
    }

    toast.textContent = message;
    toast.style.transform = 'translateX(-50%) translateY(0)';

    setTimeout(() => {
        toast.style.transform = 'translateX(-50%) translateY(100px)';
    }, 3000);
}
