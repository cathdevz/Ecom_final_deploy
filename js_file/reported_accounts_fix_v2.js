/**
 * Reported Accounts Management - Fixed Version v2
 * Displays all reported accounts from Supabase and allows banning
 * Shows loading indicator until data is ready
 */

document.addEventListener('DOMContentLoaded', function() {
    console.log('✅ Reported Accounts Module Loading...');
    
    // Detect base URL based on current page
    const baseUrl = window.location.pathname.includes('/super-admin/') ? '/super-admin' : '';
    const dataset = (document.body && document.body.dataset) ? document.body.dataset : {};
    const banEndpoint = dataset.banUrl || `${baseUrl}/api/reported-accounts/ban`;
    const bannedListEndpoint = dataset.bannedListUrl || `${baseUrl}/api/banned-accounts`;
    const reportsEndpoint = `${baseUrl}/api/reported-accounts`;
    const currentType = (document.body.getAttribute('data-initial-type') || 'all').toLowerCase();
    const allowedTypes = ['all', 'buyer', 'seller', 'rider'];
    const normalizedType = allowedTypes.includes(currentType) ? currentType : 'all';
    
    console.log('🔗 URL Detection:');
    console.log('Current path:', window.location.pathname);
    console.log('Base URL:', baseUrl);
    console.log('Ban endpoint:', banEndpoint);
    console.log('Banned list endpoint:', bannedListEndpoint);
    
    let allReports = [];
    let currentTab = 'active';

    function showStyledConfirm(message, title = 'Confirm Action', confirmText = 'Confirm', cancelText = 'Cancel') {
        return new Promise((resolve) => {
            const existingOverlay = document.getElementById('reportedAccountsConfirmOverlay');
            if (existingOverlay) {
                existingOverlay.remove();
            }

            const overlay = document.createElement('div');
            overlay.id = 'reportedAccountsConfirmOverlay';
            overlay.style.cssText = `
                position: fixed;
                inset: 0;
                background: rgba(0, 0, 0, 0.65);
                z-index: 10020;
                display: flex;
                align-items: center;
                justify-content: center;
                padding: 24px;
            `;

            const modal = document.createElement('div');
            modal.style.cssText = `
                width: min(460px, 100%);
                background: #111214;
                color: #e6f0fb;
                border: 1px solid rgba(255, 255, 255, 0.08);
                border-radius: 18px;
                box-shadow: 0 30px 100px rgba(0, 0, 0, 0.55);
                overflow: hidden;
            `;

            modal.innerHTML = `
                <div style="display:flex;align-items:flex-start;gap:14px;padding:18px 20px;border-bottom:1px solid rgba(255,255,255,0.06);background:#0e1012;">
                    <div style="width:40px;height:40px;border-radius:12px;background:#ffb020;display:flex;align-items:center;justify-content:center;flex-shrink:0;">
                        <i class="bi bi-exclamation-triangle-fill" style="color:#1b1b1b;font-size:18px;"></i>
                    </div>
                    <div style="flex:1;min-width:0;">
                        <div style="font-size:15px;font-weight:700;line-height:1.4;margin-bottom:6px;">${title}</div>
                        <div style="font-size:13px;line-height:1.6;color:#b9c3cf;word-break:break-word;">${message}</div>
                    </div>
                </div>
                <div style="display:flex;justify-content:flex-end;gap:10px;padding:16px 20px;background:#111214;">
                    <button type="button" data-action="cancel" style="padding:10px 16px;border-radius:12px;border:1px solid rgba(255,255,255,0.08);background:#1a1d21;color:#e6f0fb;font-weight:600;cursor:pointer;min-width:88px;">${cancelText}</button>
                    <button type="button" data-action="confirm" style="padding:10px 16px;border-radius:12px;border:1px solid rgba(255,176,32,0.24);background:#ffb020;color:#1b1b1b;font-weight:700;cursor:pointer;min-width:88px;">${confirmText}</button>
                </div>
            `;

            overlay.appendChild(modal);
            document.body.appendChild(overlay);

            const confirmBtn = modal.querySelector('[data-action="confirm"]');
            const cancelBtn = modal.querySelector('[data-action="cancel"]');

            const close = (result) => {
                overlay.remove();
                resolve(result);
            };

            confirmBtn.addEventListener('click', () => close(true));
            cancelBtn.addEventListener('click', () => close(false));
            overlay.addEventListener('click', (event) => {
                if (event.target === overlay) {
                    close(false);
                }
            });

            window.addEventListener('keydown', function onKeyDown(event) {
                if (event.key === 'Escape') {
                    window.removeEventListener('keydown', onKeyDown);
                    if (document.getElementById('reportedAccountsConfirmOverlay')) {
                        close(false);
                    }
                }
            }, { once: true });

            confirmBtn.focus();
        });
    }
    
    // Initialize
    init();
    
    function init() {
        console.log('🔄 Initializing reported accounts...');
        setupTabListeners();
        
        // Hide archive content by default
        const archiveContent = document.getElementById('archiveBanContent');
        if (archiveContent) {
            archiveContent.style.display = 'none';
        }
        
        // Show loading indicator initially
        showLoading();
        
        // Load active reported accounts
        setTimeout(() => {
            loadActiveReports();
        }, 100);
    }
    
    // Show loading state
    function showLoading() {
        const spinner = document.getElementById('loadingSpinner');
        const content = document.getElementById('reportsContent');
        if (spinner) spinner.style.display = 'flex';
        if (content) content.style.display = 'none';
    }
    
    // Hide loading state
    function hideLoading() {
        const spinner = document.getElementById('loadingSpinner');
        const content = document.getElementById('reportsContent');
        if (spinner) spinner.style.display = 'none';
        if (content) content.style.display = 'block';
    }
    
    // Setup tab click listeners
    function setupTabListeners() {
        const activeTab = document.querySelector('[data-tab="active"]');
        const archiveTab = document.querySelector('[data-tab="archive-ban"]');
        
        if (activeTab) {
            activeTab.addEventListener('click', () => switchTab('active'));
        }
        if (archiveTab) {
            archiveTab.addEventListener('click', () => switchTab('archive-ban'));
        }
    }
    
    // Switch between tabs
    window.switchTab = function(tabName) {
        console.log(`📑 Switching to tab: ${tabName}`);
        currentTab = tabName;
        
        // Update tab buttons
        document.querySelectorAll('.tab-button').forEach(btn => {
            btn.classList.remove('active');
            if (btn.dataset.tab === tabName) {
                btn.classList.add('active');
            }
        });
        
        // Show/hide content
        if (tabName === 'archive-ban') {
            document.getElementById('reportsContent').style.display = 'none';
            document.getElementById('archiveBanContent').style.display = 'block';
            loadBannedAccounts();
        } else {
            document.getElementById('archiveBanContent').style.display = 'none';
            document.getElementById('reportsContent').style.display = 'block';
            loadActiveReports();
        }
    };
    
    // Load active reported accounts from Supabase
    function loadActiveReports() {
        console.log('📥 Loading active reports...');
        const tableBody = document.getElementById('reports-table-body');
        const emptyState = document.getElementById('reports-empty-state');
        
        if (!tableBody) {
            console.error('❌ Table body not found!');
            hideLoading();
            return;
        }
        
        try {
            // Show loading indicator
            showLoading();
            
            // Use SSR data first if available
            const ssrRows = document.querySelectorAll('#reports-table-body .seller-table-row[data-ssr="1"]');
            console.log(`📊 Found ${ssrRows.length} SSR rows`);
            
            if (ssrRows.length > 0) {
                console.log('✅ Using server-side rendered data');
                if (emptyState) emptyState.style.display = 'none';
                hideLoading();
                return;
            }
            
            // If no SSR data, load from API
            const reportsUrl = `${reportsEndpoint}?type=${encodeURIComponent(normalizedType)}`;
            console.log('🌐 Loading from API:', reportsUrl);
            fetch(reportsUrl, {
                method: 'GET',
                credentials: 'include',
                headers: {
                    'Content-Type': 'application/json',
                    'X-Requested-With': 'XMLHttpRequest'
                }
            })
            .then(response => {
                console.log('API Response status:', response.status);
                if (!response.ok) throw new Error(`HTTP ${response.status}`);
                return response.json();
            })
            .then(data => {
                console.log('📦 API Response:', data);
                
                if (data.success && data.data) {
                    displayReports(data.data);
                    if (emptyState) emptyState.style.display = 'none';
                } else {
                    console.warn('No reports data in response');
                    if (emptyState) {
                        emptyState.style.display = 'flex';
                        emptyState.innerHTML = '<span>No reported accounts found.</span>';
                    }
                }
            })
            .catch(error => {
                console.error('❌ Error loading reports:', error);
                if (emptyState) {
                    emptyState.style.display = 'flex';
                    emptyState.innerHTML = '<span>No reported accounts found.</span>';
                }
            })
            .finally(() => {
                hideLoading();
            });
            
        } catch (error) {
            console.error('❌ Error:', error);
            hideLoading();
        }
    }
    
    // Display reports in table
    function displayReports(reports) {
        console.log(`📋 Displaying ${reports.length} reports`);
        const tableBody = document.getElementById('reports-table-body');
        
        if (!tableBody) return;
        
        tableBody.innerHTML = '';
        
        if (!reports || reports.length === 0) {
            console.log('📭 No reports to display');
            const emptyState = document.getElementById('reports-empty-state');
            if (emptyState) {
                emptyState.style.display = 'flex';
                emptyState.innerHTML = '<span>No reported accounts found.</span>';
            }
            return;
        }
        
        reports.forEach((report, index) => {
            const row = createReportRow(report, index);
            tableBody.appendChild(row);
        });
        
        console.log(`✅ Rendered ${reports.length} report rows`);
    }
    
    // Create a report row
    function createReportRow(report, index) {
        const row = document.createElement('div');
        row.className = 'seller-table-row';
        row.style.cursor = 'pointer';
        
        const reportCount = report.report_count || 1;
        const badgeClass = reportCount >= 3 ? 'level-3' : `level-${reportCount}`;
        const displayCount = Math.min(reportCount, 3);
        
        row.innerHTML = `
            <div><span class="report-badge ${badgeClass}">${displayCount}</span></div>
            <div class="font-weight-bold" title="${report.reported_display_name}">
                ${escapeHtml(report.reported_display_name || 'Unknown')}
            </div>
            <div class="truncate" title="${report.reported_email}">
                ${escapeHtml(report.reported_email || '')}
            </div>
            <div class="truncate" title="${report.reasons}">
                ${escapeHtml(report.reasons || '')}
            </div>
            <div class="truncate" title="${report.reporter_names}">
                ${escapeHtml(report.reporter_names || '')}
            </div>
            <div>${formatDate(report.last_reported_at)}</div>
            <div class="action-buttons" onclick="event.stopPropagation();">
                <button class="btn btn-sm btn-danger" onclick="banReportedAccount(${report.reported_user_id}, '${escapeHtml(report.reasons || 'Multiple reports')}', this)">
                    <i class="bi bi-ban"></i> BAN
                </button>
            </div>
        `;
        
        return row;
    }
    
    // Shared ban request logic used by both SSR and API-rendered rows
    async function handleBanAccount(userId, reason, buttonEl) {
        const confirmed = await showStyledConfirm(
            `Ban user #${userId}? Reports will be marked as reviewed.`,
            'Ban Reported Account',
            'Ban User',
            'Cancel'
        );
        if (!confirmed) {
            return;
        }
        
        const activeButton = buttonEl || document.activeElement;
        const canMutateButton = !!(activeButton && typeof activeButton.innerHTML === 'string');
        const originalHtml = canMutateButton ? activeButton.innerHTML : '';
        if (canMutateButton) {
            activeButton.disabled = true;
            activeButton.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Banning...';
        }
        
        fetch(banEndpoint, {
            method: 'POST',
            credentials: 'include',
            headers: {
                'Content-Type': 'application/json',
                'X-Requested-With': 'XMLHttpRequest'
            },
            body: JSON.stringify({
                user_id: userId,
                reason: reason || 'Multiple reports received',
                ban_type: 'permanent',
                admin_notes: 'Banned from reported accounts: ' + reason
            })
        })
        .then(response => {
            if (!response.ok) throw new Error(`HTTP ${response.status}`);
            return response.json();
        })
        .then(data => {
            console.log('✅ Ban response:', data);
            if (data.success) {
                showNotification(`User #${userId} banned successfully!`, 'success');
                // Remove from active list
                if (activeButton && activeButton.closest) {
                    const row = activeButton.closest('.seller-table-row');
                    if (row) row.remove();
                }
                // Switch to banned list
                setTimeout(() => {
                    window.switchTab('archive-ban');
                }, 500);
            } else {
                throw new Error(data.error || 'Failed to ban user');
            }
        })
        .catch(error => {
            console.error('❌ Ban error:', error);
            showNotification('Error: ' + error.message, 'error');
            if (canMutateButton) {
                activeButton.disabled = false;
                activeButton.innerHTML = originalHtml;
            }
        });
    }

    // Ban a reported account (API-rendered rows)
    window.banReportedAccount = function(userId, reason, buttonEl) {
        handleBanAccount(userId, reason, buttonEl);
    };

    // Ban a reported account (SSR rows rendered from template)
    window.banAccount = function(userId, reason, buttonEl) {
        handleBanAccount(userId, reason, buttonEl);
    };
    
    // Load banned accounts
    function loadBannedAccounts() {
        console.log('📥 Loading banned accounts...');
        console.log('🔗 Endpoint:', bannedListEndpoint);
        
        const tableBody = document.getElementById('banned-accounts-table-body');
        const emptyState = document.getElementById('banned-empty-state');
        
        if (!tableBody) {
            console.error('❌ Banned accounts table not found!');
            return;
        }
        
        // Show loading state
        tableBody.innerHTML = '<div class="seller-table-row" style="text-align: center; padding: 20px;">Loading banned accounts...</div>';
        if (emptyState) emptyState.style.display = 'none';
        
        fetch(bannedListEndpoint, {
            method: 'GET',
            credentials: 'include',
            headers: {
                'Content-Type': 'application/json',
                'X-Requested-With': 'XMLHttpRequest'
            }
        })
        .then(response => {
            console.log('📡 Response status:', response.status);
            console.log('📡 Response headers:', response.headers);
            if (!response.ok) {
                console.error('❌ Response not OK:', response.status, response.statusText);
                throw new Error(`HTTP ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            console.log('📦 Banned accounts data:', data);
            
            if (data.success && Array.isArray(data.data)) {
                displayBannedAccounts(data.data);
                if (emptyState) emptyState.style.display = 'none';
            } else {
                console.error('❌ Invalid response format:', data);
                throw new Error(data.error || 'Invalid response format');
            }
        })
        .catch(error => {
            console.error('❌ Error loading banned accounts:', error);
            tableBody.innerHTML = `<div class="seller-table-row" style="text-align: center; padding: 20px; color: red;">Error: ${error.message}</div>`;
        });
    }
    
    // Display banned accounts
    function displayBannedAccounts(accounts) {
        console.log(`📋 Displaying ${accounts.length} banned accounts`);
        const tableBody = document.getElementById('banned-accounts-table-body');
        const emptyState = document.getElementById('banned-empty-state');
        
        if (!tableBody) return;
        
        tableBody.innerHTML = '';
        
        if (!accounts || accounts.length === 0) {
            console.log('📭 No banned accounts to display');
            if (emptyState) {
                emptyState.style.display = 'flex';
                emptyState.innerHTML = '<span>No banned accounts found.</span>';
            }
            return;
        }
        
        accounts.forEach(ban => {
            const row = createBannedAccountRow(ban);
            tableBody.appendChild(row);
        });
        
        console.log(`✅ Rendered ${accounts.length} banned accounts`);
    }
    
    // Create a banned account row
    function createBannedAccountRow(ban) {
        const row = document.createElement('div');
        row.className = 'seller-table-row';
        
        // Get report count if available from the ban data
        const reportCount = ban.report_count || 1;
        const badgeClass = reportCount >= 3 ? 'level-3' : `level-${reportCount}`;
        const displayCount = Math.min(reportCount, 3);
        
        row.innerHTML = `
            <div><span class="report-badge ${badgeClass}">${displayCount}</span></div>
            <div class="font-weight-bold" title="${ban.user_display_name || ban.user_full_name || 'Unknown'}">
                ${escapeHtml(ban.user_display_name || ban.user_full_name || 'Unknown')}
            </div>
            <div class="truncate" title="${ban.user_email}">
                ${escapeHtml(ban.user_email || '')}
            </div>
            <div class="truncate" title="${ban.reason}">
                ${escapeHtml(ban.reason || 'Banned for policy violation')}
            </div>
            <div class="truncate" title="${ban.banned_by_name || 'Admin'}">
                ${escapeHtml(ban.banned_by_name || 'Admin')}
            </div>
            <div>${formatDate(ban.created_at)}</div>
            <div class="action-buttons" onclick="event.stopPropagation();">
                <button class="btn btn-sm btn-warning" onclick="unbanUser(${ban.user_id}, '${escapeHtml(ban.user_display_name || ban.user_full_name || 'User')}', this)">
                    <i class="bi bi-unlock"></i> UNBAN
                </button>
            </div>
        `;
        
        return row;
    }
    
    // Refresh banned accounts
    window.refreshBannedAccounts = function() {
        console.log('🔄 Refreshing banned accounts...');
        loadBannedAccounts();
    };
    
    // Unban user
    window.unbanUser = async function(userId, userName, buttonEl) {
        const confirmed = await showStyledConfirm(
            `Unban ${userName}?`,
            'Restore Account',
            'Unban User',
            'Cancel'
        );
        if (!confirmed) return;
        
        const originalHtml = buttonEl.innerHTML;
        buttonEl.disabled = true;
        buttonEl.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Unbanning...';
        
        fetch(`${baseUrl}/api/banned-accounts/unban`, {
            method: 'POST',
            credentials: 'include',
            headers: {
                'Content-Type': 'application/json',
                'X-Requested-With': 'XMLHttpRequest'
            },
            body: JSON.stringify({
                user_id: userId,
                restore_status: 'approved'
            })
        })
        .then(response => {
            if (!response.ok) throw new Error(`HTTP ${response.status}`);
            return response.json();
        })
        .then(data => {
            if (data.success) {
                showNotification(`${userName} unbanned successfully!`, 'success');
                loadBannedAccounts();
            } else {
                throw new Error(data.error || 'Failed to unban');
            }
        })
        .catch(error => {
            console.error('❌ Unban error:', error);
            showNotification('Error: ' + error.message, 'error');
            buttonEl.disabled = false;
            buttonEl.innerHTML = originalHtml;
        });
    };
    
    // Show notification
    function showNotification(message, type = 'info') {
        const notification = document.createElement('div');
        notification.className = `notification ${type}`;
        notification.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 15px 20px;
            border-radius: 8px;
            color: white;
            background: ${type === 'success' ? '#28a745' : type === 'error' ? '#dc3545' : '#17a2b8'};
            z-index: 9999;
            box-shadow: 0 4px 12px rgba(0,0,0,0.15);
            animation: slideIn 0.3s ease-out;
        `;
        notification.innerHTML = `
            <i class="bi bi-${type === 'success' ? 'check-circle' : 'exclamation-circle'}"></i>
            ${message}
        `;
        
        document.body.appendChild(notification);
        
        setTimeout(() => {
            notification.remove();
        }, 3000);
    }
    
    // Format date
    function formatDate(dateStr) {
        if (!dateStr) return 'N/A';
        const date = new Date(dateStr);
        return date.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: '2-digit' });
    }
    
    // Escape HTML
    function escapeHtml(text) {
        if (!text) return '';
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
});
