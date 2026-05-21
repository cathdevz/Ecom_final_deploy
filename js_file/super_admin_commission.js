// Super Admin Commission Management Page (wired to backend)
document.addEventListener('DOMContentLoaded', async function() {
  try {
    await loadData();
    await refreshBalanceDisplay();
    setupFilters();
    setupPrintButton();
    setupWithdrawButton();
    setupHistoryButton();
    setupModalCloseHandlers();
    
    // Auto-refresh balance every 10 seconds
    setInterval(async () => {
      await refreshBalanceDisplay();
    }, 10000);
  } catch (e) {
    console.error('[commission] init failed', e);
  }
});

function peso(n) { return `₱${Number(n || 0).toFixed(2)}`; }

function showCustomAlert(message, type = 'info') {
    // Create modal overlay
    const overlay = document.createElement('div');
    overlay.style.cssText = 'position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,0.5);z-index:10001;display:flex;align-items:center;justify-content:center;';
    
    // Determine colors based on type
    let iconColor = '#3b82f6';
    let iconClass = 'bi-info-circle';
    
    if (type === 'error') {
        iconColor = '#ef4444';
        iconClass = 'bi-exclamation-circle';
    } else if (type === 'success') {
        iconColor = '#22c55e';
        iconClass = 'bi-check-circle';
    }
    
    // Create modal content
    const modal = document.createElement('div');
    modal.style.cssText = `
        background: rgba(40, 40, 40, 0.95);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 2px solid rgba(255,255,255,0.2);
        border-radius: 12px;
        padding: 24px;
        max-width: 400px;
        width: 90%;
        box-shadow: 0 8px 32px rgba(0,0,0,0.5);
        animation: slideIn 0.3s ease-out;
    `;
    
    modal.innerHTML = `
        <style>
            @keyframes slideIn {
                from {
                    opacity: 0;
                    transform: translateY(-20px);
                }
                to {
                    opacity: 1;
                    transform: translateY(0);
                }
            }
        </style>
        <div style="display: flex; align-items: flex-start; gap: 12px;">
            <div style="flex-shrink: 0;">
                <i class="bi ${iconClass}" style="font-size: 24px; color: ${iconColor};"></i>
            </div>
            <div style="flex: 1;">
                <p style="margin: 0; color: #fff; font-size: 14px; line-height: 1.5; word-wrap: break-word;">${message}</p>
            </div>
        </div>
        <div style="display: flex; gap: 8px; justify-content: flex-end; margin-top: 16px;">
            <button id="alertOkBtn" type="button" style="
                padding: 8px 16px;
                border-radius: 6px;
                border: 1px solid rgba(255,255,255,0.3);
                background: ${type === 'error' ? 'rgba(239, 68, 68, 0.2)' : type === 'success' ? 'rgba(34, 197, 94, 0.2)' : 'rgba(59, 130, 246, 0.2)'};
                color: #fff;
                cursor: pointer;
                font-weight: 500;
                font-size: 12px;
                transition: all 0.2s ease;
            ">OK</button>
        </div>
    `;
    
    overlay.appendChild(modal);
    document.body.appendChild(overlay);
    
    // Handle button click
    const okBtn = modal.querySelector('#alertOkBtn');
    okBtn.addEventListener('click', () => {
        overlay.remove();
    });
    
    // Close on overlay click
    overlay.addEventListener('click', (e) => {
        if (e.target === overlay) {
            overlay.remove();
        }
    });
    
    // Focus button
    okBtn.focus();
}

let commissionData = [];

async function loadData() {
  const rateEl = document.getElementById('commission-rate');
  const tableBody = document.getElementById('commission-table-body');
  const emptyEl = document.getElementById('emptyState');
  const totalsSalesEl = document.getElementById('total-sales');
  const totalsCommissionEl = document.getElementById('total-commission');
  
  // Show loading indicators
  if (rateEl) rateEl.innerHTML = '<i class="bi bi-hourglass-split"></i> Loading...';
  if (totalsSalesEl) totalsSalesEl.innerHTML = '<i class="bi bi-hourglass-split"></i> Loading...';
  if (totalsCommissionEl) totalsCommissionEl.innerHTML = '<i class="bi bi-hourglass-split"></i> Loading...';
  
  // Show loading message in empty state (div-based, properly centered)
  if (tableBody) tableBody.innerHTML = '';
  if (emptyEl) emptyEl.style.display = 'flex';
  if (emptyEl) emptyEl.innerHTML = '<span style="display:flex; align-items:center; gap:8px;"><i class="bi bi-hourglass-split"></i> Loading commission data...</span>';
  
  try {
    const response = await fetch('/api/commissions', {
      headers: { 'Accept': 'application/json' },
      credentials: 'include'
    });
    const data = await response.json();
    
    if (!response.ok || data.error) {
      throw new Error(data.error || 'Failed to load commission data');
    }
    
    // Update rate
    if (rateEl) rateEl.textContent = `${data.rate}%`;
    
    // Update totals
    if (totalsSalesEl) totalsSalesEl.textContent = peso(data.total_sales);
    if (totalsCommissionEl) totalsCommissionEl.textContent = peso(data.total_commission);
    
    // Store data for filtering
    commissionData = data.items || [];
    
    // Render table and setup filters
    if (emptyEl) emptyEl.style.display = 'none';
    filterTableData();
    
  } catch (error) {
    console.error('Error loading commission data:', error);
    if (rateEl) rateEl.textContent = 'Error';
    if (totalsSalesEl) totalsSalesEl.textContent = 'Error';
    if (totalsCommissionEl) totalsCommissionEl.textContent = 'Error';
    if (tableBody) tableBody.innerHTML = '';
    if (emptyEl) emptyEl.style.display = 'flex';
    if (emptyEl) emptyEl.innerHTML = `<span style="color:#ef4444;"><i class="bi bi-exclamation-circle"></i> Error loading data: ${error.message}</span>`;
  }
}

function setupFilters() {
  const yearSelect = document.getElementById('yearSelect');
  const monthSelect = document.getElementById('monthSelect');
  const resetBtn = document.getElementById('resetFilters');
  
  if (!yearSelect || !monthSelect) return;
  
  // Populate year filter
  const now = new Date();
  const currentYear = now.getFullYear();
  const currentMonth = now.getMonth() + 1;
  
  const years = new Set();
  commissionData.forEach(item => {
    if (item.created_at) {
      const year = new Date(item.created_at).getFullYear();
      if (Number.isFinite(year)) years.add(year);
    }
  });
  if (years.size === 0) years.add(currentYear);
  const sortedYears = Array.from(years).sort((a,b) => a - b);
  
  yearSelect.innerHTML = '<option value="">All</option>' + sortedYears.map(y => `<option value="${y}">${y}</option>`).join('');
  
  // Set to "All" by default (no filters)
  yearSelect.value = '';
  monthSelect.value = '';
  
  // Add event listeners for real-time filtering
  yearSelect.addEventListener('change', filterTableData);
  monthSelect.addEventListener('change', filterTableData);
  
  // Reset button functionality
  if (resetBtn) {
    resetBtn.addEventListener('click', () => {
      yearSelect.value = '';
      monthSelect.value = '';
      filterTableData();
    });
  }
  
  // Initial filter (shows all data)
  filterTableData();
}

function filterTableData() {
  const yearSelect = document.getElementById('yearSelect');
  const monthSelect = document.getElementById('monthSelect');
  const tableBody = document.getElementById('commission-table-body');
  const emptyEl = document.getElementById('emptyState');
  const totalsSalesEl = document.getElementById('total-sales');
  const totalsCommEl = document.getElementById('total-commission');
  
  if (!tableBody || !yearSelect || !monthSelect) return;
  
  const selectedYear = yearSelect.value ? parseInt(yearSelect.value) : null;
  const selectedMonth = monthSelect.value ? parseInt(monthSelect.value) : null;
  
  // Filter commission data based on selected year and month
  const filteredData = commissionData.filter(item => {
    if (!item.created_at) return false;
    
    const itemDate = new Date(item.created_at);
    const itemYear = itemDate.getFullYear();
    const itemMonth = itemDate.getMonth() + 1;
    
    // Filter by year if selected
    if (selectedYear && itemYear !== selectedYear) return false;
    
    // Filter by month if selected
    if (selectedMonth && itemMonth !== selectedMonth) return false;
    
    return true;
  });
  
  // Clear table
  tableBody.innerHTML = '';
  
  // Calculate filtered totals
  let filteredTotalSales = 0;
  let filteredTotalCommission = 0;
  
  filteredData.forEach(item => {
    filteredTotalSales += parseFloat(item.sale_amount || 0);
    filteredTotalCommission += parseFloat(item.commission || 0);
  });
  
  // Update totals display
  if (totalsSalesEl) {
    totalsSalesEl.textContent = peso(filteredTotalSales);
  }
  if (totalsCommEl) {
    totalsCommEl.textContent = peso(filteredTotalCommission);
  }
  
  // Populate table with filtered data
  if (filteredData.length === 0) {
    if (emptyEl) emptyEl.style.display = 'flex';
  } else {
    if (emptyEl) emptyEl.style.display = 'none';
    filteredData.forEach(item => {
      tableBody.appendChild(createTableRow(item));
    });
  }
}

function setupPrintButton() {
  const printBtn = document.getElementById('printMonthlyRecords');
  const yearSelect = document.getElementById('yearSelect');
  const monthSelect = document.getElementById('monthSelect');
  
  if (!printBtn) return;
  
  printBtn.addEventListener('click', async () => {
    // Get current date for fallback
    const now = new Date();
    const currentYear = now.getFullYear();
    const currentMonth = now.getMonth() + 1;
    
    // Get selected values
    const selectedYear = yearSelect && yearSelect.value ? parseInt(yearSelect.value) : currentYear;
    const selectedMonth = monthSelect && monthSelect.value ? parseInt(monthSelect.value) : currentMonth;
    
    try {
      printBtn.disabled = true;
      printBtn.innerHTML = '<i class="bi bi-hourglass-split"></i> Loading monthly records...';
      
      const response = await fetch(`/api/commissions/monthly?year=${selectedYear}&month=${selectedMonth}`, {
        credentials: 'include',
        cache: 'no-store'
      });
      
      if (!response.ok) throw new Error('Failed to fetch records');
      
      const data = await response.json();
      
      if (data.error) {
        throw new Error(data.error);
      }
      
      // Check if we have valid data
      if (!data.success) {
        throw new Error(data.error || 'Invalid response from server');
      }
      
      // Create print-friendly HTML
      const printWindow = window.open('', '_blank');
      const monthNames = ["", "January", "February", "March", "April", "May", "June",
                        "July", "August", "September", "October", "November", "December"];
      const monthName = monthNames[selectedMonth] || 'Unknown';
      
      let recordsHtml = '';
      if (data.records && data.records.length > 0) {
        recordsHtml = data.records.map(record => `
          <tr>
            <td>${record.order_no || ''}</td>
            <td>${record.order_date || ''}</td>
            <td>${record.seller_name || ''}</td>
            <td>${record.buyer_name || ''}</td>
            <td>${record.product_name || ''}</td>
            <td style="text-align: center;">${record.qty || 0}</td>
            <td style="text-align: right;">₱${(record.price || 0).toFixed(2)}</td>
            <td style="text-align: right;">₱${(record.sale_amount || 0).toFixed(2)}</td>
            <td style="text-align: right;">₱${(record.commission || 0).toFixed(2)}</td>
          </tr>
        `).join('');
      } else {
        recordsHtml = `
          <tr>
            <td colspan="9" style="text-align: center; padding: 40px;">No commission records found for ${monthName} ${selectedYear}</td>
          </tr>
        `;
      }
      
      const printHtml = `
        <!DOCTYPE html>
        <html>
        <head>
          <title>Monthly Commission Records - ${monthName} ${selectedYear}</title>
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
            <h1>Monthly Commission Records</h1>
          </div>
          <div class="summary">
            <div class="summary-item"><strong>Period:</strong> ${monthName} ${selectedYear}</div>
            <div class="summary-item"><strong>Commission Rate:</strong> ${data.rate || 5}%</div>
            <div class="summary-item"><strong>Total Orders:</strong> ${data.total_orders || 0}</div>
            <div class="summary-item"><strong>Total Items Sold:</strong> ${data.total_items || 0}</div>
            <div class="summary-item"><strong>Total Sales:</strong> ₱${(data.monthly_total_sales || 0).toFixed(2)}</div>
            <div class="summary-item"><strong>Total Commission:</strong> ₱${(data.monthly_total_commission || 0).toFixed(2)}</div>
          </div>
          
          <table>
            <thead>
              <tr>
                <th>Order #</th>
                <th>Date</th>
                <th>Seller</th>
                <th>Buyer</th>
                <th>Product</th>
                <th>Qty</th>
                <th>Price</th>
                <th>Sale Amount</th>
                <th>Commission</th>
              </tr>
            </thead>
            <tbody>
              ${recordsHtml}
            </tbody>
            ${data.records && data.records.length > 0 ? `
            <tfoot>
              <tr class="total-row">
                <td colspan="7" style="text-align: right;"><strong>Total:</strong></td>
                <td style="text-align: right;">₱${(data.monthly_total_sales || 0).toFixed(2)}</td>
                <td style="text-align: right;">₱${(data.monthly_total_commission || 0).toFixed(2)}</td>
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
      showCustomAlert(`Failed to load monthly records: ${error.message || 'Please try again.'}`, 'error');
    } finally {
      printBtn.disabled = false;
      printBtn.innerHTML = '<i class="bi bi-printer"></i> Print Monthly Records';
    }
  });
}

function setupModalCloseHandlers() {
  // Withdraw modal close handlers
  const withdrawModal = document.getElementById('withdrawModal');
  const closeWithdrawModal = document.getElementById('closeWithdrawModal');
  const cancelWithdraw = document.getElementById('cancelWithdraw');
  
  if (closeWithdrawModal) {
    closeWithdrawModal.addEventListener('click', () => {
      if (withdrawModal) {
        withdrawModal.style.display = 'none';
        // Hide history section when closing modal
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
        // Hide history section when closing modal
        const historySection = document.getElementById('withdrawHistorySection');
        if (historySection) historySection.style.display = 'none';
        const toggleBtn = document.getElementById('toggleHistoryBtn');
        const historyBtnText = document.getElementById('historyBtnText');
        if (toggleBtn) toggleBtn.classList.remove('active');
        if (historyBtnText) historyBtnText.textContent = 'Show History';
      }
    });
  }
  
  // Close modals when clicking outside
  window.addEventListener('click', (event) => {
    if (withdrawModal && event.target === withdrawModal) {
      withdrawModal.style.display = 'none';
      // Hide history section when closing modal
      const historySection = document.getElementById('withdrawHistorySection');
      if (historySection) historySection.style.display = 'none';
      const toggleBtn = document.getElementById('toggleHistoryBtn');
      const historyBtnText = document.getElementById('historyBtnText');
      if (toggleBtn) toggleBtn.classList.remove('active');
      if (historyBtnText) historyBtnText.textContent = 'Show History';
    }
  });
}

async function loadCommissionBalance() {
  try {
    const response = await fetch('/api/commissions/balance', {
      headers: { 'Accept': 'application/json' },
      credentials: 'include'
    });
    const data = await response.json();
    
    if (!response.ok || data.error) {
      throw new Error(data.error || 'Failed to load balance');
    }
    
    return {
      totalCommission: data.total_commission || 0,
      totalWithdrawn: data.total_withdrawn || 0,
      availableBalance: data.available_balance || 0
    };
  } catch (error) {
    console.error('Error loading commission balance:', error);
    return {
      totalCommission: 0,
      totalWithdrawn: 0,
      availableBalance: 0
    };
  }
}

async function refreshBalanceDisplay() {
  const balanceEl = document.getElementById('available-balance');
  if (!balanceEl) return;
  
  // Show loading indicator
  balanceEl.innerHTML = '<i class="bi bi-hourglass-split"></i> Loading...';
  
  try {
    const balance = await loadCommissionBalance();
    balanceEl.textContent = peso(balance.availableBalance);
  } catch (error) {
    console.error('Error refreshing balance display:', error);
    balanceEl.textContent = 'Error';
  }
}

function setupWithdrawButton() {
  const withdrawBtn = document.getElementById('withdrawButton');
  const withdrawModal = document.getElementById('withdrawModal');
  
  if (!withdrawBtn || !withdrawModal) return;
  
  withdrawBtn.addEventListener('click', async () => {
    // Fetch current balance
    const balance = await loadCommissionBalance();
    const availableBalance = balance.availableBalance;
    const balanceText = peso(availableBalance);
    
    // Populate modal
    const totalCommEl = document.getElementById('modalAvailableBalance');
    const maxAmountEl = document.getElementById('maxAmount');
    const withdrawalAmountEl = document.getElementById('withdrawalAmount');
    const withdrawalNotesEl = document.getElementById('withdrawalNotes');
    const withdrawErrorEl = document.getElementById('withdrawError');
    
    if (totalCommEl) {
      totalCommEl.textContent = balanceText;
    }
    if (maxAmountEl) {
      maxAmountEl.textContent = balanceText;
    }
    if (withdrawalAmountEl) {
      withdrawalAmountEl.value = '';
      withdrawalAmountEl.max = availableBalance;
    }
    if (withdrawalNotesEl) {
      withdrawalNotesEl.value = '';
    }
    if (withdrawErrorEl) {
      withdrawErrorEl.style.display = 'none';
      withdrawErrorEl.textContent = '';
    }
    
    // No history section in this simplified modal
    
    // Show modal
    withdrawModal.style.display = 'block';
    
    // Set up auto-refresh for balance while modal is open
    let balanceRefreshInterval = setInterval(async () => {
      const updatedBalance = await loadCommissionBalance();
      const updatedBalanceText = peso(updatedBalance.availableBalance);
      
      if (totalCommEl) {
        totalCommEl.textContent = updatedBalanceText;
      }
      if (maxAmountEl) {
        maxAmountEl.textContent = updatedBalanceText;
      }
      if (withdrawalAmountEl) {
        withdrawalAmountEl.max = updatedBalance.availableBalance;
        // If current amount exceeds new balance, show warning
        const currentAmount = parseFloat(withdrawalAmountEl.value) || 0;
        if (currentAmount > updatedBalance.availableBalance && currentAmount > 0) {
          if (withdrawErrorEl) {
            withdrawErrorEl.textContent = `Available balance has changed. Maximum: ${updatedBalanceText}`;
            withdrawErrorEl.style.display = 'block';
          }
        }
      }
    }, 5000); // Refresh every 5 seconds
    
    // Clear interval when modal closes
    const clearIntervalOnClose = () => {
      clearInterval(balanceRefreshInterval);
      withdrawModal.removeEventListener('close', clearIntervalOnClose);
    };
    
    // Handle confirm withdrawal
    const confirmWithdraw = document.getElementById('confirmWithdraw');
    if (confirmWithdraw) {
      // Remove existing listeners by cloning
      const newConfirmBtn = confirmWithdraw.cloneNode(true);
      confirmWithdraw.parentNode.replaceChild(newConfirmBtn, confirmWithdraw);
      
      newConfirmBtn.addEventListener('click', async () => {
        // Get fresh balance before processing
        const currentBalance = await loadCommissionBalance();
        const amount = parseFloat(withdrawalAmountEl.value);
        const notes = withdrawalNotesEl.value.trim();
        
        // Validation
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
          if (withdrawErrorEl) {
            withdrawErrorEl.style.display = 'none';
          }
          
          clearInterval(balanceRefreshInterval);
          
          const response = await fetch('/api/commissions/withdraw', {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
            },
            credentials: 'include',
            body: JSON.stringify({
              withdrawal_amount: amount,
              notes: notes
            })
          });
          
          const data = await response.json();
          
          if (!response.ok || data.error) {
            throw new Error(data.error || 'Failed to process withdrawal');
          }
          
          showCustomAlert('Withdrawal request created successfully!', 'success');
          withdrawModal.style.display = 'none';
          
          // Reload data and refresh balance display
          await loadData();
          await refreshBalanceDisplay();
          
        } catch (error) {
          console.error('Error processing withdrawal:', error);
          if (withdrawErrorEl) {
            withdrawErrorEl.textContent = error.message || 'Failed to process withdrawal. Please try again.';
            withdrawErrorEl.style.display = 'block';
          }
          // Restart balance refresh
          balanceRefreshInterval = setInterval(async () => {
            const updatedBalance = await loadCommissionBalance();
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
    
    // Clear interval when modal is closed
    const closeButtons = [document.getElementById('closeWithdrawModal'), document.getElementById('cancelWithdraw')];
    closeButtons.forEach(btn => {
      if (btn) {
        const originalHandler = btn.onclick;
        btn.onclick = () => {
          clearInterval(balanceRefreshInterval);
          if (originalHandler) originalHandler();
          if (withdrawModal) withdrawModal.style.display = 'none';
        };
      }
    });
  });
}

function setupHistoryButton() {
  // This function is now handled within the withdraw modal
  // The history button is now inside the withdraw modal
  const toggleHistoryBtn = document.getElementById('toggleHistoryBtn');
  const historySection = document.getElementById('withdrawHistorySection');
  const historyBtnText = document.getElementById('historyBtnText');
  
  if (!toggleHistoryBtn || !historySection) return;
  
  toggleHistoryBtn.addEventListener('click', async () => {
    const isVisible = historySection.style.display !== 'none' && historySection.style.display !== '';
    
    if (isVisible) {
      // Hide history
      historySection.style.display = 'none';
      toggleHistoryBtn.classList.remove('active');
      if (historyBtnText) historyBtnText.textContent = 'Show History';
    } else {
      // Show history
      historySection.style.display = 'block';
      toggleHistoryBtn.classList.add('active');
      if (historyBtnText) historyBtnText.textContent = 'Hide History';
      // Load history if not already loaded
      await loadWithdrawalHistory();
    }
  });
}

async function loadWithdrawalHistory() {
  const historyTableBody = document.getElementById('historyTableBody');
  
  if (!historyTableBody) return;
  
  historyTableBody.innerHTML = '<tr><td colspan="4" style="padding: 40px; text-align: center; color: #fff;"><i class="bi bi-hourglass-split"></i> Loading withdrawal history...</td></tr>';
  
  try {
    const response = await fetch('/api/commissions/withdrawals/history', {
      headers: { 'Accept': 'application/json' },
      credentials: 'include'
    });
    
    const data = await response.json();
    
    if (!response.ok || data.error) {
      throw new Error(data.error || 'Failed to load withdrawal history');
    }
    
    const withdrawals = data.withdrawals || [];
    
    if (withdrawals.length === 0) {
      historyTableBody.innerHTML = '<tr><td colspan="4" style="padding: 40px; text-align: center; color: #fff;">No withdrawal history found.</td></tr>';
      return;
    }
    
    // Reverse withdrawals to show oldest first, then calculate running balance
    const reversedWithdrawals = [...withdrawals].reverse();
    
    // Calculate running balance - start from the oldest withdrawal's total_commission
    let runningBalance = 0;
    
    // Initialize running balance from the oldest (first in reversed array) withdrawal
    if (reversedWithdrawals.length > 0) {
      runningBalance = reversedWithdrawals[0].total_commission || 0;
    }
    
    // Generate table rows with decreasing balance
    historyTableBody.innerHTML = reversedWithdrawals.map((w, index) => {
      // Try to get date from created_at, or use current date as fallback
      let dateStr = 'N/A';
      if (w.created_at) {
        const date = new Date(w.created_at);
        dateStr = date.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' });
      } else if (w.year && w.month) {
        // Fallback to year/month if created_at is not available
        const monthName = getMonthName(w.month);
        dateStr = `${monthName} ${w.year}`;
      }
      
      // Show current balance before subtracting this withdrawal
      const balanceBeforeWithdrawal = runningBalance;
      
      // Subtract this withdrawal for next row
      runningBalance -= (w.withdrawal_amount || 0);
      
      return `
        <tr style="border-bottom: 1px solid rgba(255,255,255,0.15);">
          <td style="padding: 12px; color: #fff;">${dateStr}</td>
          <td style="padding: 12px; text-align: right; color: #fff;">${peso(balanceBeforeWithdrawal)}</td>
          <td style="padding: 12px; text-align: right; font-weight: 600; color: #fff;">${peso(w.withdrawal_amount)}</td>
          <td style="padding: 12px; color: #fff; font-size: 13px;">${w.notes || '-'}</td>
        </tr>
      `;
    }).join('');
    
  } catch (error) {
    console.error('Error loading withdrawal history:', error);
    historyTableBody.innerHTML = `<tr><td colspan="4" style="padding: 40px; text-align: center; color: #fff;">Withdrawal history not available</td></tr>`;
  }
}

function getMonthName(month) {
  const monthNames = ["", "January", "February", "March", "April", "May", "June",
                    "July", "August", "September", "October", "November", "December"];
  return monthNames[month] || 'Unknown';
}

function createTableRow(item) {
  const row = document.createElement('div');
  row.className = 'commission-row';
  const status = (item.status || 'earned').toLowerCase();
  const statusClass = `status-${status}`;
  const statusText = status.charAt(0).toUpperCase() + status.slice(1);

  row.innerHTML = `
    <div>${item.order_no || item.order_id || ''}</div>
    <div>${item.seller || ''}</div>
    <div>${item.buyer || ''}</div>
    <div>${item.product || ''}</div>
    <div>${peso(item.sale_amount)}</div>
    <div>${peso(item.commission)}</div>
    <div><span class="status-badge ${statusClass}">${statusText}</span></div>
  `;
  return row;
}
