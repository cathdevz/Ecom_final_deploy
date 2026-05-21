document.addEventListener('DOMContentLoaded', () => {
  const elTotal = document.getElementById('riderTotalEarnings');
  const elMonth = document.getElementById('riderMonthEarnings');
  const elWeek = document.getElementById('riderWeekEarnings');
  const ctx = document.getElementById('earningsChart');
  const yearSelect = document.getElementById('yearSelectRider');
  const monthSelect = document.getElementById('monthSelectRider');
  const resetFiltersBtn = document.getElementById('resetFiltersRider');
  const chartTitle = document.getElementById('riderChartTitle');
  let chart;
  let riderListData = [];

  function peso(n) {
    const v = Number(n || 0);
    return `₱${v.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  }

  async function loadEarningsList() {
    try {
      const res = await fetch('/api/rider/earnings/list', { credentials: 'same-origin' });
      if (!res.ok) throw new Error('failed');
      const rows = await res.json();
      riderListData = Array.isArray(rows) ? rows : [];
    } catch (e) {
      console.warn('Failed to load earnings list');
    }
  }

  async function updateStatsCards() {
    try {
      const res = await fetch('/api/rider/stats', { credentials: 'same-origin' });
      if (!res.ok) throw new Error('failed');
      const stats = await res.json();
      
      // Update stats elements
      const totalEarningsEl = document.getElementById('totalEarnings');
      const totalDeliveriesEl = document.getElementById('totalDeliveries');
      const todayEarningsEl = document.getElementById('todayEarnings');
      const averageDailyEl = document.getElementById('averageDaily');
      
      if (totalEarningsEl) totalEarningsEl.textContent = peso(stats.total_earnings || 0);
      if (totalDeliveriesEl) totalDeliveriesEl.textContent = stats.total_deliveries || 0;
      if (todayEarningsEl) todayEarningsEl.textContent = peso(stats.today_earnings || 0);
      if (averageDailyEl) {
        const avg = stats.total_deliveries > 0 ? Math.round((stats.total_earnings || 0) / stats.total_deliveries) : 0;
        averageDailyEl.textContent = peso(avg);
      }
    } catch (e) {
      console.warn('Failed to load stats:', e);
    }
  }

  function ensureChart(labels, values) {
    const data = {
      labels,
      datasets: [{
        label: 'Daily Earnings',
        data: values,
        borderColor: '#22c55e',
        backgroundColor: 'rgba(34,197,94,0.1)',
        fill: true,
        tension: 0.3,
        pointRadius: 2,
      }]
    };
    const options = {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: { label: c => peso(c.parsed.y) }
        }
      },
      scales: {
        y: {
          beginAtZero: true,
          ticks: { callback: v => `₱${Number(v).toFixed(0)}` },
          grid: { color: 'rgba(0,0,0,0.05)' }
        },
        x: { grid: { display: false } }
      }
    };
    if (ctx) {
      const parent = ctx.parentElement;
      if (parent && !parent.style.height) {
        parent.style.height = '280px';
      }
      if (!ctx.getAttribute('height') && !ctx.style.height) {
        ctx.style.height = '260px';
      }
    }
    if (chart) {
      chart.data = data;
      chart.options = options;
      chart.update();
    } else if (ctx) {
      chart = new Chart(ctx, { type: 'line', data, options });
    }
  }

  function updateTotalsFromList(rows) {
    const sumAll = rows.reduce((acc, r) => acc + Number(r.shipping || 0), 0);
    const now = new Date();
    const y = now.getFullYear();
    const m = now.getMonth();
    const startOfMonth = new Date(y, m, 1);
    const startOfWeek = new Date(now); startOfWeek.setDate(now.getDate() - 6);
    const monthSum = rows.filter(r => r.created_at && new Date(r.created_at) >= startOfMonth)
                         .reduce((a, r) => a + Number(r.shipping || 0), 0);
    const weekSum = rows.filter(r => r.created_at && new Date(r.created_at) >= startOfWeek)
                        .reduce((a, r) => a + Number(r.shipping || 0), 0);
    if (elTotal) elTotal.textContent = peso(sumAll);
    if (elMonth) elMonth.textContent = peso(monthSum);
    if (elWeek) elWeek.textContent = peso(weekSum);
  }

  function selectedFilters() {
    const y = yearSelect && yearSelect.value ? Number(yearSelect.value) : null;
    const m = monthSelect && monthSelect.value ? Number(monthSelect.value) : null;
    return { year: y, month: m };
  }

  function updateChartTitle({year, month}) {
    if (!chartTitle) return;
    if (year && month) {
      const mNames = ["","January","February","March","April","May","June","July","August","September","October","November","December"];
      chartTitle.textContent = `Earnings Overview — ${mNames[month]} ${year}`;
    } else if (year) {
      chartTitle.textContent = `Earnings Overview — ${year}`;
    } else {
      chartTitle.textContent = 'Earnings Overview';
    }
  }

  async function loadSeriesFromApi(days = 30) {
    const { year, month } = selectedFilters();
    updateChartTitle({year, month});
    const params = new URLSearchParams();
    if (year) params.set('year', String(year));
    if (month) params.set('month', String(month));
    if (!year && !month) params.set('days', String(days));
    const url = `/api/rider/earnings/series?${params.toString()}`;
    try {
      const res = await fetch(url, { credentials: 'same-origin', cache: 'no-store' });
      if (!res.ok) throw new Error('series_failed');
      const rows = await res.json();
      if (!year && !month) {
        const labels = [];
        const values = [];
        const map = new Map(rows.map(r => [String(r.day), Number(r.total || 0)]));
        const today = new Date();
        const toISO = (d) => `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
        for (let i = days - 1; i >= 0; i--) {
          const d = new Date(today); d.setDate(today.getDate() - i);
          const k = toISO(d);
          labels.push(k);
          values.push(Number(map.get(k) || 0));
        }
        ensureChart(labels, values);
      } else {
        const labels = rows.map(r => String(r.day));
        const values = rows.map(r => Number(r.total || 0));
        ensureChart(labels, values);
      }
      updateTotalsFromList(riderListData);
    } catch (e) {
      console.warn('Series API failed, falling back to list aggregation');
      const { year, month } = selectedFilters();
      let rows = riderListData.slice();
      if (year) rows = rows.filter(r => r.created_at && new Date(r.created_at).getFullYear() === year);
      if (month) rows = rows.filter(r => r.created_at && (new Date(r.created_at).getMonth()+1) === month);
      const map = new Map();
      rows.forEach(r => {
        const dateISO = r.created_at ? new Date(r.created_at).toISOString().slice(0,10) : '';
        const add = Number(r.shipping || 0);
        if (!dateISO) return;
        map.set(dateISO, (map.get(dateISO) || 0) + add);
      });
      const labels = Array.from(map.keys()).sort();
      const values = labels.map(k => Number(map.get(k) || 0));
      ensureChart(labels, values);
    }
  }

  function initYearOptions() {
    if (!yearSelect) return;
    const now = new Date();
    const currentYear = now.getFullYear();
    const firstOpt = document.createElement('option');
    firstOpt.value = '';
    firstOpt.textContent = 'All';
    yearSelect.appendChild(firstOpt);
    for (let y = currentYear; y >= currentYear - 5; y--) {
      const opt = document.createElement('option');
      opt.value = String(y);
      opt.textContent = String(y);
      yearSelect.appendChild(opt);
    }
    
    // Set to "All" by default (no filters)
    yearSelect.value = '';
    if (monthSelect) {
      monthSelect.value = '';
    }
  }

  function bindFilters() {
    if (yearSelect) yearSelect.addEventListener('change', () => {
      if (!yearSelect.value && monthSelect) monthSelect.value = '';
      loadSeriesFromApi(30);
    });
    if (monthSelect) monthSelect.addEventListener('change', () => {
      if (monthSelect.value && yearSelect && !yearSelect.value) {
        const now = new Date();
        yearSelect.value = String(now.getFullYear());
      }
      loadSeriesFromApi(30);
    });
    if (resetFiltersBtn) resetFiltersBtn.addEventListener('click', () => {
      if (yearSelect) yearSelect.value = '';
      if (monthSelect) monthSelect.value = '';
      loadSeriesFromApi(30);
    });

    const printBtn = document.getElementById('printMonthlyRecordsRider');
    if (printBtn) {
      printBtn.addEventListener('click', async () => {
        const { year, month } = selectedFilters();
        const now = new Date();
        const currentYear = now.getFullYear();
        const currentMonth = now.getMonth() + 1;
        const printYear = year || currentYear;
        const printMonth = month || currentMonth;
        
        try {
          printBtn.disabled = true;
          printBtn.innerHTML = '<i class="bi bi-hourglass-split"></i> Loading...';
          
          const response = await fetch(`/api/rider/product-records/monthly?year=${printYear}&month=${printMonth}`, {
            credentials: 'same-origin',
            cache: 'no-store'
          });
          
          if (!response.ok) throw new Error('Failed to fetch records');
          
          const data = await response.json();
          if (data.error) throw new Error(data.error);
          
          const printWindow = window.open('', '_blank');
          const monthNames = ["", "January", "February", "March", "April", "May", "June",
                            "July", "August", "September", "October", "November", "December"];
          const monthName = monthNames[printMonth] || 'Unknown';
          
          let recordsHtml = '';
          if (data.records && data.records.length > 0) {
            recordsHtml = data.records.map(record => `
              <tr>
                <td>${record.order_no || ''}</td>
                <td>${record.order_date || ''}</td>
                <td>${record.customer_name || ''}</td>
                <td>${record.customer_phone || ''}</td>
                <td style="text-align: center;">${record.sellers_delivered || 0}</td>
                <td style="text-align: center;">${record.total_items || 0}</td>
                <td style="text-align: right;">₱${(record.shipping || 0).toFixed(2)}</td>
                <td style="text-align: right;">₱${(record.shipping_fee || 0).toFixed(2)}</td>
              </tr>
            `).join('');
          } else {
            recordsHtml = `
              <tr>
                <td colspan="8" style="text-align: center; padding: 40px;">No delivery records found for ${monthName} ${printYear}</td>
              </tr>
            `;
          }
          
          const printHtml = `
            <!DOCTYPE html>
            <html>
            <head>
              <title>Monthly Delivery Records - ${monthName} ${printYear}</title>
              <style>
                body { font-family: Arial, sans-serif; margin: 20px; }
                .header { text-align: center; margin-bottom: 30px; }
                .logo { max-width: 150px; height: auto; margin-bottom: 15px; }
                h1 { text-align: center; color: #333; margin: 10px 0; }
                .summary { margin: 20px 0; padding: 15px; background: #f5f5f5; border-radius: 5px; }
                .summary-item { margin: 5px 0; }
                table { width: 100%; border-collapse: collapse; margin: 20px 0; }
                th, td { border: 1px solid #ddd; padding: 12px; text-align: left; }
                th { background-color: #f8f9fa; font-weight: bold; }
                .total-row { font-weight: bold; background-color: #f8f9fa; }
                @media print {
                  body { margin: 10px; }
                  .no-print { display: none; }
                }
              </style>
            </head>
            <body>
              <div class="header">
                <img src="/static/images/logo.png" alt="Stravo" class="logo">
                <h1>Monthly Delivery Records</h1>
              </div>
              <div class="summary">
                <div class="summary-item"><strong>Period:</strong> ${monthName} ${printYear}</div>
                <div class="summary-item"><strong>Total Deliveries:</strong> ${data.total_deliveries || 0}</div>
                <div class="summary-item"><strong>Total Items Delivered:</strong> ${data.total_items || 0}</div>
                <div class="summary-item"><strong>Total Earnings:</strong> ₱${(data.monthly_total || 0).toFixed(2)}</div>
              </div>
              
              <table>
                <thead>
                  <tr>
                    <th>Order #</th>
                    <th>Date</th>
                    <th>Customer Name</th>
                    <th>Phone</th>
                    <th>Sellers</th>
                    <th>Items</th>
                    <th>Earnings</th>
                    <th>Shipping Fee</th>
                  </tr>
                </thead>
                <tbody>
                  ${recordsHtml}
                </tbody>
                ${data.records && data.records.length > 0 ? `
                <tfoot>
                  <tr class="total-row">
                    <td colspan="6" style="text-align: right;"><strong>Total:</strong></td>
                    <td style="text-align: right;">₱${(data.monthly_total || 0).toFixed(2)}</td>
                    <td style="text-align: right;">-</td>
                  </tr>
                </tfoot>
                ` : ''}
              </table>
              
              <div class="no-print" style="text-align: center; margin-top: 30px;">
                <button onclick="window.print()" style="padding: 10px 20px; background: #22c55e; color: white; border: none; border-radius: 5px; cursor: pointer;">
                  <i class="bi bi-printer"></i> Print
                </button>
                <button onclick="window.close()" style="margin-left: 10px; padding: 10px 20px; background: #6c757d; color: white; border: none; border-radius: 5px; cursor: pointer;">
                  Close
                </button>
              </div>
            </body>
            </html>
          `;
          
          printWindow.document.write(printHtml);
          printWindow.document.close();
          
        } catch (error) {
          console.error('Error printing monthly records:', error);
          alert('Failed to load monthly records. Please try again.');
        } finally {
          printBtn.disabled = false;
          printBtn.innerHTML = '<i class="bi bi-printer"></i> Print Monthly Records';
        }
      });
    }
  }

  async function init() {
    await loadEarningsList();
    await updateStatsCards();
    initYearOptions();
    bindFilters();
    setupWithdrawButton();
    setupHistoryButton();
    setupModalCloseHandlers();
    refreshBalanceDisplay();
    
    // Auto-refresh balance every 10 seconds
    setInterval(async () => {
      await refreshBalanceDisplay();
    }, 10000);
    
    loadSeriesFromApi(30);
  }

  init();
});

function peso(n) {
  const v = Number(n || 0);
  return `₱${v.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

async function loadRiderBalance() {
  try {
    const response = await fetch('/api/rider/earnings/balance', {
      credentials: 'same-origin',
      headers: { 'Accept': 'application/json' }
    });
    const data = await response.json();
    
    if (!response.ok || data.error) {
      throw new Error(data.error || 'Failed to load balance');
    }
    
    return {
      totalEarnings: data.total_earnings || 0,
      totalWithdrawn: data.total_withdrawn || 0,
      availableBalance: data.available_balance || 0
    };
  } catch (error) {
    console.error('Error loading rider balance:', error);
    return {
      totalEarnings: 0,
      totalWithdrawn: 0,
      availableBalance: 0
    };
  }
}

async function refreshBalanceDisplay() {
  const balanceEl = document.getElementById('availableBalance');
  if (!balanceEl) return;
  
  try {
    const balance = await loadRiderBalance();
    balanceEl.textContent = peso(balance.availableBalance);
  } catch (error) {
    console.error('Error refreshing balance display:', error);
  }
}

function setupModalCloseHandlers() {
  const withdrawModal = document.getElementById('withdrawModal');
  const closeWithdrawModal = document.getElementById('closeWithdrawModal');
  const cancelWithdraw = document.getElementById('cancelWithdraw');
  
  if (closeWithdrawModal) {
    closeWithdrawModal.addEventListener('click', () => {
      if (withdrawModal) {
        withdrawModal.style.display = 'none';
        const historySection = document.getElementById('withdrawHistorySection');
        if (historySection) historySection.style.display = 'none';
        const toggleBtn = document.getElementById('toggleHistoryBtn');
        const historyBtnText = document.getElementById('historyBtnText');
        if (toggleBtn) toggleBtn.classList.remove('active');
        if (historyBtnText) historyBtnText.textContent = 'Show History';
      }
    });
  }
  
  if (cancelWithdraw) {
    cancelWithdraw.addEventListener('click', () => {
      if (withdrawModal) {
        withdrawModal.style.display = 'none';
        const historySection = document.getElementById('withdrawHistorySection');
        if (historySection) historySection.style.display = 'none';
        const toggleBtn = document.getElementById('toggleHistoryBtn');
        const historyBtnText = document.getElementById('historyBtnText');
        if (toggleBtn) toggleBtn.classList.remove('active');
        if (historyBtnText) historyBtnText.textContent = 'Show History';
      }
    });
  }
  
  window.addEventListener('click', (event) => {
    if (withdrawModal && event.target === withdrawModal) {
      withdrawModal.style.display = 'none';
      const historySection = document.getElementById('withdrawHistorySection');
      if (historySection) historySection.style.display = 'none';
      const toggleBtn = document.getElementById('toggleHistoryBtn');
      const historyBtnText = document.getElementById('historyBtnText');
      if (toggleBtn) toggleBtn.classList.remove('active');
      if (historyBtnText) historyBtnText.textContent = 'Show History';
    }
  });
}

function setupWithdrawButton() {
  const withdrawBtn = document.getElementById('withdrawButton');
  const withdrawModal = document.getElementById('withdrawModal');
  
  if (!withdrawBtn || !withdrawModal) return;
  
  withdrawBtn.addEventListener('click', async () => {
    const balance = await loadRiderBalance();
    const availableBalance = balance.availableBalance;
    const balanceText = peso(availableBalance);
    
    const totalCommEl = document.getElementById('totalEarningsAvailable');
    const maxAmountEl = document.getElementById('maxAmount');
    const withdrawalAmountEl = document.getElementById('withdrawalAmount');
    const withdrawalNotesEl = document.getElementById('withdrawalNotes');
    const withdrawErrorEl = document.getElementById('withdrawError');
    
    if (totalCommEl) totalCommEl.textContent = balanceText;
    if (maxAmountEl) maxAmountEl.textContent = balanceText;
    if (withdrawalAmountEl) {
      withdrawalAmountEl.value = '';
      withdrawalAmountEl.max = availableBalance;
    }
    if (withdrawalNotesEl) withdrawalNotesEl.value = '';
    if (withdrawErrorEl) {
      withdrawErrorEl.style.display = 'none';
      withdrawErrorEl.textContent = '';
    }
    
    const historySection = document.getElementById('withdrawHistorySection');
    const toggleHistoryBtn = document.getElementById('toggleHistoryBtn');
    const historyBtnText = document.getElementById('historyBtnText');
    if (historySection) historySection.style.display = 'none';
    if (toggleHistoryBtn) toggleHistoryBtn.classList.remove('active');
    if (historyBtnText) historyBtnText.textContent = 'Show History';
    
    withdrawModal.style.display = 'block';
    
    let balanceRefreshInterval = setInterval(async () => {
      const updatedBalance = await loadRiderBalance();
      const updatedBalanceText = peso(updatedBalance.availableBalance);
      if (totalCommEl) totalCommEl.textContent = updatedBalanceText;
      if (maxAmountEl) maxAmountEl.textContent = updatedBalanceText;
      if (withdrawalAmountEl) {
        withdrawalAmountEl.max = updatedBalance.availableBalance;
        const currentAmount = parseFloat(withdrawalAmountEl.value) || 0;
        if (currentAmount > updatedBalance.availableBalance && currentAmount > 0) {
          if (withdrawErrorEl) {
            withdrawErrorEl.textContent = `Available balance has changed. Maximum: ${updatedBalanceText}`;
            withdrawErrorEl.style.display = 'block';
          }
        }
      }
    }, 5000);
    
    const confirmWithdraw = document.getElementById('confirmWithdraw');
    if (confirmWithdraw) {
      const newConfirmBtn = confirmWithdraw.cloneNode(true);
      confirmWithdraw.parentNode.replaceChild(newConfirmBtn, confirmWithdraw);
      
      newConfirmBtn.addEventListener('click', async () => {
        const currentBalance = await loadRiderBalance();
        const amount = parseFloat(withdrawalAmountEl.value);
        const notes = withdrawalNotesEl.value.trim();
        
        if (!amount || amount <= 0) {
          if (withdrawErrorEl) {
            withdrawErrorEl.textContent = 'Please enter a valid withdrawal amount';
            withdrawErrorEl.style.display = 'block';
          }
          return;
        }
        
        if (amount > currentBalance.availableBalance) {
          if (withdrawErrorEl) {
            withdrawErrorEl.textContent = `Withdrawal amount cannot exceed available balance (${peso(currentBalance.availableBalance)})`;
            withdrawErrorEl.style.display = 'block';
          }
          return;
        }
        
        try {
          newConfirmBtn.disabled = true;
          newConfirmBtn.innerHTML = '<i class="bi bi-hourglass-split"></i> Processing...';
          if (withdrawErrorEl) withdrawErrorEl.style.display = 'none';
          
          clearInterval(balanceRefreshInterval);
          
          const response = await fetch('/api/rider/earnings/withdraw', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            credentials: 'same-origin',
            body: JSON.stringify({
              withdrawal_amount: amount,
              notes: notes
            })
          });
          
          const data = await response.json();
          
          if (!response.ok || data.error) {
            throw new Error(data.error || 'Failed to process withdrawal');
          }
          
          alert('Withdrawal request created successfully!');
          withdrawModal.style.display = 'none';
          await refreshBalanceDisplay();
          
        } catch (error) {
          console.error('Error processing withdrawal:', error);
          if (withdrawErrorEl) {
            withdrawErrorEl.textContent = error.message || 'Failed to process withdrawal. Please try again.';
            withdrawErrorEl.style.display = 'block';
          }
          balanceRefreshInterval = setInterval(async () => {
            const updatedBalance = await loadRiderBalance();
            const updatedBalanceText = peso(updatedBalance.availableBalance);
            if (totalCommEl) totalCommEl.textContent = updatedBalanceText;
            if (maxAmountEl) maxAmountEl.textContent = updatedBalanceText;
            if (withdrawalAmountEl) withdrawalAmountEl.max = updatedBalance.availableBalance;
          }, 5000);
        } finally {
          newConfirmBtn.disabled = false;
          newConfirmBtn.innerHTML = 'Confirm Withdrawal';
        }
      });
    }
  });
}

function setupHistoryButton() {
  const toggleHistoryBtn = document.getElementById('toggleHistoryBtn');
  const historySection = document.getElementById('withdrawHistorySection');
  const historyBtnText = document.getElementById('historyBtnText');
  
  if (!toggleHistoryBtn || !historySection) return;
  
  toggleHistoryBtn.addEventListener('click', async () => {
    const isVisible = historySection.style.display !== 'none' && historySection.style.display !== '';
    
    if (isVisible) {
      historySection.style.display = 'none';
      toggleHistoryBtn.classList.remove('active');
      if (historyBtnText) historyBtnText.textContent = 'Show History';
    } else {
      historySection.style.display = 'block';
      toggleHistoryBtn.classList.add('active');
      if (historyBtnText) historyBtnText.textContent = 'Hide History';
      await loadWithdrawalHistory();
    }
  });
}

async function loadWithdrawalHistory() {
  const historyTableBody = document.getElementById('historyTableBody');
  if (!historyTableBody) return;
  
  historyTableBody.innerHTML = '<tr><td colspan="4" style="padding:40px;text-align:center;color:#fff;">Loading...</td></tr>';
  
  try {
    const response = await fetch('/api/rider/earnings/withdrawals/history', {
      credentials: 'same-origin',
      headers: { 'Accept': 'application/json' }
    });
    
    const data = await response.json();
    
    if (!response.ok || data.error) {
      throw new Error(data.error || 'Failed to load withdrawal history');
    }
    
    const withdrawals = data.withdrawals || [];
    
    if (withdrawals.length === 0) {
      historyTableBody.innerHTML = '<tr><td colspan="4" style="padding:40px;text-align:center;color:#fff;">No withdrawal history found.</td></tr>';
      return;
    }
    
    // Reverse withdrawals to show oldest first, then calculate running balance
    const reversedWithdrawals = [...withdrawals].reverse();
    
    // Calculate running balance - start from the oldest withdrawal's total_earnings
    let runningBalance = 0;
    
    // Initialize running balance from the oldest (first in reversed array) withdrawal
    if (reversedWithdrawals.length > 0) {
      runningBalance = reversedWithdrawals[0].total_earnings || 0;
    }
    
    // Generate table rows with decreasing balance
    historyTableBody.innerHTML = reversedWithdrawals.map((w, index) => {
      const date = new Date(w.created_at);
      const dateStr = date.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' });
      
      // Show current balance before subtracting this withdrawal
      const balanceBeforeWithdrawal = runningBalance;
      
      // Subtract this withdrawal for next row
      runningBalance -= (w.withdrawal_amount || 0);
      
      return `
        <tr style="border-bottom:1px solid rgba(255,255,255,0.15);">
          <td style="padding:12px;color:#fff;">${dateStr}</td>
          <td style="padding:12px;text-align:right;color:#fff;">${peso(balanceBeforeWithdrawal)}</td>
          <td style="padding:12px;text-align:right;font-weight:600;color:#fff;">${peso(w.withdrawal_amount)}</td>
          <td style="padding:12px;color:#fff;font-size:13px;">${w.notes || '-'}</td>
        </tr>
      `;
    }).join('');
    
  } catch (error) {
    console.error('Error loading withdrawal history:', error);
    historyTableBody.innerHTML = `<tr><td colspan="4" style="padding:40px;text-align:center;color:#fff;">Error loading history: ${error.message}</td></tr>`;
  }
}
