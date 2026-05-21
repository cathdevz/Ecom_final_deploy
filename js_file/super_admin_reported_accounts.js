document.addEventListener('DOMContentLoaded', function() {
    console.log('super_admin_reported_accounts.js loaded successfully');
    let allReports = [];
    let currentPage = 1;
    let lastTotalPages = 1;
    let currentTab = 'active';
    const dataset = (document.body && document.body.dataset) ? document.body.dataset : {};
    const banEndpoint = dataset.banUrl || '/super-admin/api/reported-accounts/ban';
    const unbanEndpoint = dataset.unbanUrl || '/super-admin/api/banned-accounts/unban';
    const bannedListEndpoint = dataset.bannedListUrl || '/super-admin/api/banned-accounts';
    
    // Initialize
    function init() {
        extractSSRData();
        setupEventListeners();
        // Load active reported accounts (not banned accounts) - this will show them in the Active tab
        loadActiveReports();
    }
    
    // Show loading state - EXACT COPY from seller approval
    function showLoading() {
        const spinner = document.getElementById('loadingSpinner');
        const content = document.getElementById('reportsContent');
        if (spinner) spinner.style.display = 'flex';
        if (content) content.style.display = 'none';
    }
    
    // Hide loading state - EXACT COPY from seller approval
    function hideLoading() {
        const spinner = document.getElementById('loadingSpinner');
        const content = document.getElementById('reportsContent');
        if (spinner) spinner.style.display = 'none';
        if (content) content.style.display = 'block';
    }
    
    // Load banned accounts with loading state - EXACT COPY from seller approval pattern
    function loadBannedAccounts() {
        // Show loading state - EXACT COPY from seller approval
        const tbody = document.getElementById('bannedAccountsTableBody');
        if (tbody) {
            tbody.innerHTML = '<div class="loading-state"><div class="loading-spinner"></div>Loading banned accounts...</div>';
        }
        
        fetch(bannedListEndpoint, {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
            }
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                updateBannedAccountsTable(data.data || []);
            } else {
                console.error('Error loading banned accounts:', data.error);
                if (tbody) {
                    tbody.innerHTML = '<div class="loading-state" style="color: #ff4444;">Error loading banned accounts</div>';
                }
                showNotification('Error loading banned accounts: ' + data.error, 'error');
            }
        })
        .catch(error => {
            console.error('Error fetching banned accounts:', error);
            if (tbody) {
                tbody.innerHTML = '<div class="loading-state" style="color: #ff4444;">Error fetching banned accounts</div>';
            }
            showNotification('Error fetching banned accounts', 'error');
        });
    }
    
    // Update banned accounts table
    function updateBannedAccountsTable(bannedUsers) {
        const tbody = document.getElementById('bannedAccountsTableBody');
        if (!tbody) return;
        
        tbody.innerHTML = '';
        
        if (bannedUsers.length === 0) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="8" style="text-align: center; padding: 40px; color: #6c757d;">
                        <div style="display: flex; flex-direction: column; align-items: center; gap: 10px;">
                            <i class="bi bi-shield-check" style="font-size: 48px; color: #28a745;"></i>
                            <div>
                                <strong>No Banned Accounts</strong>
                                <p style="margin: 10px 0 0 0; color: #6c757d;">There are currently no banned users in the system.</p>
                            </div>
                        </div>
                    </td>
                </tr>
            `;
            return;
        }
        
        bannedUsers.forEach((user, index) => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>
                    <div class="user-info">
                        <strong>${user.user_display_name}</strong>
                        <span class="user-id">ID: ${user.user_id}</span>
                    </div>
                </td>
                <td>${user.user_email}</td>
                <td>
                    <span class="role-badge role-${user.user_role}">${user.user_role}</span>
                </td>
                <td>
                    <div class="reason-text">${user.reason.substring(0, 100)}${user.reason.length > 100 ? '...' : ''}</div>
                </td>
                <td>
                    <span class="ban-type-badge ban-${user.ban_type}">${user.ban_type}</span>
                </td>
                <td>
                    <div class="date-info">${formatDate(user.created_at)}</div>
                </td>
                <td>
                    <span class="status-badge status-${user.status}">${user.status}</span>
                </td>
                <td>
                    <div class="action-buttons">
                        <button class="btn btn-sm btn-warning unban-btn" onclick="unbanUser('${user.user_id}', '${user.user_display_name}')" id="unban-btn-${user.user_id}">
                            <i class="bi bi-unlock"></i> Unban
                        </button>
                    </div>
                </td>
            `;
            tbody.appendChild(row);
        });
    }
    
    // Format date
    function formatDate(dateString) {
        if (!dateString) return 'N/A';
        const date = new Date(dateString);
        return date.toLocaleDateString('en-US', {
            year: 'numeric',
            month: 'short',
            day: '2-digit'
        });
    }
    
    // Unban user with loading state - EXACT COPY from seller approval pattern
    function unbanUser(userId, userName) {
        if (!confirm(`Are you sure you want to unban ${userName}?`)) {
            return;
        }
        
        const __start = Date.now();
        setUnbanActionLoading(userId, true);
        
        const unbanData = {
            user_id: userId,
            restore_status: 'approved'
        };
        
        fetch(unbanEndpoint, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(unbanData)
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showNotification(`${userName} has been unbanned successfully!`, 'success');
                // Refresh banned accounts list
                loadBannedAccounts();
            } else {
                showNotification('Error unbanning user: ' + data.error, 'error');
            }
        })
        .catch(error => {
            console.error('Error unbanning user:', error);
            showNotification('Error unbanning user', 'error');
        })
        .finally(() => {
            const __elapsed = Date.now() - __start;
            if (__elapsed < 2000) {
                setTimeout(() => {
                    setUnbanActionLoading(userId, false);
                }, 2000 - __elapsed);
            } else {
                setUnbanActionLoading(userId, false);
            }
        });
    }
    
    // Set unban action loading state - EXACT COPY from seller approval pattern
    function setUnbanActionLoading(userId, isLoading) {
        const unbanBtn = document.querySelector(`#unban-btn-${userId}`);
        if (unbanBtn) {
            unbanBtn.disabled = isLoading;
            unbanBtn.innerHTML = isLoading ? '<span class="loading-spinner"></span> Unbanning…' : '<i class="bi bi-unlock"></i> Unban';
        }
    }
    
    // Show notification
    function showNotification(message, type = 'info') {
        // Create notification element
        const notification = document.createElement('div');
        notification.className = `notification ${type}`;
        notification.innerHTML = `
            <i class="bi bi-${type === 'success' ? 'check-circle' : 'exclamation-circle'}"></i>
            ${message}
        `;
        
        // Add to page
        document.body.appendChild(notification);
        
        // Remove after 3 seconds
        setTimeout(() => {
            if (notification.parentNode) {
                notification.parentNode.removeChild(notification);
            }
        }, 3000);
    }
    
    // Refresh banned accounts (global function for template access)
    window.refreshBannedAccounts = function() {
        loadBannedAccounts();
    }
    
    // Extract server-side rendered data
    function extractSSRData() {
        const ssrRows = document.querySelectorAll('#reports-table-body .seller-table-row[data-ssr="1"]');
        
        ssrRows.forEach(row => {
            const report = {
                reported_user_id: parseInt(row.dataset.reportedUserId || row.dataset.reported_user_id),
                report_count: parseInt(row.dataset.reportCount || row.dataset.report_count || 1),
                report_ids: row.dataset.reportIds || row.dataset.report_ids || '',
                reporter_names: row.dataset.reporterNames || row.dataset.reporter_names || '',
                reporter_emails: row.dataset.reporterEmails || row.dataset.reporter_emails || '',
                reporter_ids: row.dataset.reporterIds || row.dataset.reporter_ids || '',
                reason: row.dataset.reason || '',
                description: row.dataset.description || '',
                status: row.dataset.status || 'pending',
                admin_notes: row.dataset.adminNotes || row.dataset.admin_notes || '',
                reported_display_name: row.dataset.reportedDisplayName || row.dataset.reported_display_name || '',
                reported_email: row.dataset.reportedEmail || row.dataset.reported_email || '',
                reported_role: row.dataset.reportedRole || row.dataset.reported_role || '',
                created_at: row.dataset.createdAt || row.dataset.created_at || '',
                updated_at: row.dataset.updatedAt || row.dataset.updated_at || '',
                last_reported_at: row.dataset.lastReportedAt || row.dataset.last_reported_at || ''
            };
            
            allReports.push(report);
        });
        
        console.log('Extracted SSR reports:', allReports.length);
        if (allReports.length > 0) {
            console.log('Sample report:', allReports[0]);
        }
    }
    
    // Setup event listeners
    function setupEventListeners() {
        console.log('Event listeners setup complete');
        
        // Test modal elements exist
        const modal = document.getElementById('detailModal');
        const modalBody = document.getElementById('modal-body');
        const modalTitle = document.getElementById('modal-body'); // We'll use modal-body for both title and content
        
        console.log('Modal elements check:', {
            modal: !!modal,
            modalBody: !!modalBody,
            modalTitle: !!modalTitle
        });
        
        // Row click to show details
        document.querySelectorAll('.seller-table-row[data-ssr="1"]').forEach(row => {
            row.addEventListener('click', () => {
                const userId = row.dataset.reportedUserId;
                if (userId) {
                    viewReportDetails(userId);
                }
            });
        });
    }
    
    // Switch tab function
    window.switchTab = function(tabName) {
        currentTab = tabName;
        
        // Update tab buttons
        document.querySelectorAll('.tab-button').forEach(btn => {
            btn.classList.remove('active');
            if (btn.dataset.tab === tabName) {
                btn.classList.add('active');
            }
        });
        
        // Load appropriate data
        if (tabName === 'archive-ban') {
            loadBannedAccounts();
        } else {
            showActiveReports();
        }
    };
    
    // Load banned accounts from archive
    async function loadBannedAccounts() {
        const tableBody = document.getElementById('reports-table-body');
        const emptyState = document.getElementById('reports-empty-state');
        const tableHeader = document.querySelector('.seller-table-header');
        
        if (!tableBody) return;
        
        try {
            showLoading();
            tableBody.innerHTML = '';
            
            // Update table header for archive view
            if (tableHeader && !tableHeader.dataset.archiveMode) {
                tableHeader.dataset.archiveMode = 'true';
                tableHeader.innerHTML = `
                    <div>Status</div>
                    <div>Name</div>
                    <div>Email</div>
                    <div>Reason</div>
                    <div>Banned By</div>
                    <div>Ban Date</div>
                    <div>Ban Type</div>
                    <div>Action</div>
                `;
            }
            
            const response = await fetch(bannedListEndpoint, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                    'X-Requested-With': 'XMLHttpRequest'
                }
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const result = await response.json();
            
            if (!result.success) {
                throw new Error(result.error || 'Failed to load banned accounts');
            }
            
            const bannedAccounts = result.data || [];
            
            if (bannedAccounts.length === 0) {
                if (emptyState) {
                    emptyState.style.display = 'flex';
                    emptyState.innerHTML = '<span>No banned accounts found.</span>';
                }
                tableBody.innerHTML = '';
            } else {
                if (emptyState) {
                    emptyState.style.display = 'none';
                }
                
                bannedAccounts.forEach(ban => {
                    const row = createBannedAccountRow(ban);
                    tableBody.appendChild(row);
                });
            }
            
        } catch (error) {
            console.error('Error loading banned accounts:', error);
            showError('Failed to load banned accounts: ' + error.message);
            if (emptyState) {
                emptyState.style.display = 'flex';
                emptyState.innerHTML = '<span>Error loading banned accounts.</span>';
            }
        } finally {
            hideLoading();
        }
    }
    
    // Create row for banned account
    function createBannedAccountRow(ban) {
        const row = document.createElement('div');
        row.className = 'seller-table-row archive-row';
        row.setAttribute('data-archive-mode', 'true');
        row.setAttribute('data-ban-id', ban.ban_id);
        row.setAttribute('data-user-id', ban.user_id);
        
        const banDate = ban.created_at ? new Date(ban.created_at).toLocaleDateString('en-US', {
            year: 'numeric',
            month: 'short',
            day: 'numeric'
        }) : 'N/A';
        
        const expiresDate = ban.expires_at ? new Date(ban.expires_at).toLocaleDateString('en-US', {
            year: 'numeric',
            month: 'short',
            day: 'numeric'
        }) : (ban.ban_type === 'permanent' ? 'Permanent' : 'N/A');
        
        const banTypeLabel = ban.ban_type === 'permanent' ? 'Permanent' : 'Temporary';
        const banTypeBadgeClass = ban.ban_type === 'permanent' ? 'bg-danger' : 'bg-warning';
        const banTypeDisplay = ban.ban_type === 'temporary' && expiresDate !== 'N/A'
            ? `${banTypeLabel} (until ${expiresDate})`
            : banTypeLabel;
        
        row.innerHTML = `
            <div><span class="badge bg-danger">BANNED</span></div>
            <div class="font-weight-bold">${ban.user_display_name || 'N/A'}</div>
            <div class="truncate" title="${ban.user_email || ''}">${ban.user_email || ''}</div>
            <div class="truncate" title="${ban.reason || ''}">${ban.reason || ''}</div>
            <div class="truncate" title="${ban.banned_by_name || 'Super Admin'}">${ban.banned_by_name || 'Super Admin'}</div>
            <div>${banDate}</div>
            <div>
                <span class="badge ${banTypeBadgeClass}">${banTypeDisplay}</span>
            </div>
            <div class="action-buttons">
                <button class="btn btn-sm btn-outline-secondary" onclick="unbanAccount('${ban.user_id}')">
                    UNBAN
                </button>
            </div>
        `;
        
        return row;
    }
    
    function removeActiveReportRow(userId) {
        const selector = `.seller-table-row[data-reported-user-id="${userId}"]`;
        const row = document.querySelector(selector);
        if (row) {
            const tableBody = document.getElementById('reports-table-body');
            row.remove();
            if (tableBody && !tableBody.querySelector('.seller-table-row:not([data-archive-mode="true"])')) {
                const emptyState = document.getElementById('reports-empty-state');
                if (emptyState) {
                    emptyState.style.display = 'flex';
                    emptyState.innerHTML = '<span>No reported accounts found.</span>';
                }
            }
        }
    }

    // Unban account from archive
    window.unbanAccount = async function(userId) {
        showCustomConfirm('Unban this account and restore access?', async () => {
            try {
                showLoading();
                const response = await fetch(unbanEndpoint, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-Requested-With': 'XMLHttpRequest'
                    },
                    body: JSON.stringify({
                        user_id: parseInt(userId, 10)
                    })
                });

                const result = await response.json().catch(() => ({}));

                if (!response.ok || !result.success) {
                    const errorMessage = (result && result.error) ? result.error : `HTTP error! status: ${response.status}`;
                    throw new Error(errorMessage);
                }

                showSuccess('Account unbanned successfully');
                loadBannedAccounts();
            } catch (error) {
                console.error('Error unbanning account:', error);
                showError('Failed to unban account: ' + error.message);
            } finally {
                hideLoading();
            }
        });
    };

    // Load active reported accounts from API or SSR data
    function loadActiveReports() {
        console.log('Loading active reported accounts...');
        const tableBody = document.getElementById('reports-table-body');
        const emptyState = document.getElementById('reports-empty-state');
        const reportsEndpoint = '/super-admin/api/reported-accounts';
        
        if (!tableBody) {
            console.error('Table body not found');
            return;
        }
        
        // Check if we have SSR data
        const ssrRows = tableBody.querySelectorAll('.seller-table-row[data-ssr="1"]');
        console.log('Found SSR rows:', ssrRows.length);
        
        if (ssrRows.length > 0) {
            console.log('Using server-side rendered data');
            if (emptyState) emptyState.style.display = 'none';
            return;
        }
        
        // No SSR data, load from API
        console.log('Fetching from API:', reportsEndpoint);
        fetch(reportsEndpoint, {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
                'X-Requested-With': 'XMLHttpRequest'
            }
        })
        .then(response => {
            console.log('API Response status:', response.status, response.statusText);
            
            if (response.status === 401) {
                throw new Error('Not authenticated. Please log in first.');
            }
            
            if (!response.ok) {
                throw new Error(`HTTP ${response.status} ${response.statusText}`);
            }
            return response.json();
        })
        .then(data => {
            console.log('API Response data:', data);
            
            tableBody.innerHTML = '';
            
            if (data.success && data.data && data.data.length > 0) {
                console.log('Rendering', data.data.length, 'reports');
                data.data.forEach(report => {
                    const row = document.createElement('div');
                    row.className = 'seller-table-row';
                    row.style.cursor = 'pointer';
                    
                    const reportCount = report.report_count || 1;
                    const badgeClass = reportCount >= 3 ? 'level-3' : `level-${reportCount}`;
                    const displayCount = Math.min(reportCount, 3);
                    
                    row.innerHTML = `
                        <div><span class="report-badge ${badgeClass}">${displayCount}</span></div>
                        <div class="font-weight-bold">${report.reported_display_name || 'N/A'}</div>
                        <div class="truncate" title="${report.reported_email || ''}">${report.reported_email || ''}</div>
                        <div class="truncate" title="${report.reasons || ''}">${report.reasons || ''}</div>
                        <div class="truncate" title="${report.reporter_names || ''}">${report.reporter_names || ''}</div>
                        <div>${new Date(report.last_reported_at).toLocaleDateString() || 'N/A'}</div>
                        <div class="action-buttons">
                            <button class="btn btn-sm btn-info" onclick="banAccount('${report.reported_user_id}', '${(report.reasons || '').replace(/'/g, "\\'")}')">
                                <i class="bi bi-x-circle"></i> BAN
                            </button>
                        </div>
                    `;
                    tableBody.appendChild(row);
                });
                if (emptyState) emptyState.style.display = 'none';
            } else if (data.success && (!data.data || data.data.length === 0)) {
                console.log('No reports found');
                tableBody.innerHTML = '';
                if (emptyState) {
                    emptyState.style.display = 'flex';
                    emptyState.innerHTML = '<span>No reported accounts found.</span>';
                }
            } else {
                console.error('Unexpected response format:', data);
                throw new Error(data.error || 'Unexpected response format');
            }
        })
        .catch(error => {
            console.error('Error loading active reports:', error);
            console.error('Error details:', error.message);
            tableBody.innerHTML = '';
            if (emptyState) {
                emptyState.style.display = 'flex';
                emptyState.innerHTML = `<span>Error loading reported accounts: ${error.message}</span>`;
            }
        });
    }
    
    // Show active reports
    function showActiveReports() {
        const tableHeader = document.querySelector('.seller-table-header');
        
        // Restore original header if it was changed
        if (tableHeader && tableHeader.dataset.archiveMode) {
            tableHeader.removeAttribute('data-archive-mode');
            tableHeader.innerHTML = `
                <div>Report Count</div>
                <div>Name</div>
                <div>Email</div>
                <div>Reasons</div>
                <div>Reporters</div>
                <div>Last Reported</div>
                <div>Action</div>
            `;
        }
        
        // Load the data
        loadActiveReports();
    }
    
    // View report details - delegated to ban_details.js
    window.viewReportDetails = function(reportedUserId) {
        // Let ban_details.js handle the modal
        console.log('viewReportDetails delegated to ban_details.js');
    }
    
    // Ban account
    window.banAccount = async function(userId, reason) {
        showCustomConfirm('Are you sure you want to ban this account? This action will save the account to the ban database.', async () => {
            try {
                showLoading();
                
                // Sanitize reason to prevent issues with special characters
                const sanitizedReason = (reason && reason.trim()) ? reason.trim() : 'Violation of terms of service';
                
                const response = await fetch(banEndpoint, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-Requested-With': 'XMLHttpRequest'
                    },
                    body: JSON.stringify({
                        user_id: parseInt(userId),
                        reason: sanitizedReason,
                        ban_type: 'permanent',
                        admin_notes: 'Banned from reported accounts page'
                    })
                });
                
                const result = await response.json().catch(() => ({}));
                
                if (!response.ok || !result.success) {
                    const errorMessage = (result && result.error) ? result.error : `HTTP error! status: ${response.status}`;
                    throw new Error(errorMessage);
                }
                
                removeActiveReportRow(userId);
                showSuccess('Account banned successfully and saved to database');
                // Switch to archive tab to show the banned account
                setTimeout(() => {
                    switchTab('archive-ban');
                }, 300);
                
            } catch (error) {
                console.error('Error banning account:', error);
                showError('Failed to ban account: ' + error.message);
            } finally {
                hideLoading();
            }
        });
    };
    
    // Update report status
    window.updateReportStatus = async function(reportedUserId, status) {
        showCustomConfirm(`Are you sure you want to ${status} all reports for this user?`, async () => {
            try {
                showLoading();
                
                const response = await fetch('/super-admin/api/reported-accounts/update-status', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-Requested-With': 'XMLHttpRequest'
                    },
                    body: JSON.stringify({
                        reported_user_id: reportedUserId,
                        status: status
                    })
                });
                
                if (!response.ok) {
                    throw new Error(`HTTP error! status: ${response.status}`);
                }
                
                const result = await response.json();
                
                if (!result.success) {
                    throw new Error(result.error || 'Failed to update report status');
                }
                
                showSuccess('Report status updated successfully');
                // Reload the page to show updated status
                window.location.reload();
                
                // Close modal if open
                const detailModal = document.getElementById('detailModal');
                if (detailModal) {
                    detailModal.style.display = 'none';
                }
                
            } catch (error) {
                console.error('Error updating report status:', error);
                showError('Failed to update report status. Please try again.');
            } finally {
                hideLoading();
            }
        });
    };
    
    // Helper functions
    function showLoading() {
        const loading = document.getElementById('loading-indicator');
        if (loading) loading.style.display = 'block';
    }
    
    function hideLoading() {
        const loading = document.getElementById('loading-indicator');
        if (loading) loading.style.display = 'none';
    }
    
    function showError(message) {
        console.error(message);
        showCustomAlert(message, 'error');
    }
    
    function showSuccess(message) {
        showCustomAlert(message, 'success');
    }
    
    function showCustomAlert(message, type = 'info') {
        // Create modal overlay
        const overlay = document.createElement('div');
        overlay.style.cssText = 'position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,0.5);z-index:10001;display:flex;align-items:center;justify-content:center;';
        
        // Determine colors based on type
        let bgColor = 'rgba(59, 130, 246, 0.1)';
        let borderColor = 'rgba(59, 130, 246, 0.3)';
        let iconColor = '#3b82f6';
        let iconClass = 'bi-info-circle';
        
        if (type === 'error') {
            bgColor = 'rgba(239, 68, 68, 0.1)';
            borderColor = 'rgba(239, 68, 68, 0.3)';
            iconColor = '#ef4444';
            iconClass = 'bi-exclamation-circle';
        } else if (type === 'success') {
            bgColor = 'rgba(34, 197, 94, 0.1)';
            borderColor = 'rgba(34, 197, 94, 0.3)';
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
    
    function showCustomConfirm(message, onConfirm, onCancel) {
        // Create modal overlay
        const overlay = document.createElement('div');
        overlay.style.cssText = 'position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,0.5);z-index:10001;display:flex;align-items:center;justify-content:center;';
        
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
                    <i class="bi bi-question-circle" style="font-size: 24px; color: #f59e0b;"></i>
                </div>
                <div style="flex: 1;">
                    <p style="margin: 0; color: #fff; font-size: 14px; line-height: 1.5; word-wrap: break-word;">${message}</p>
                </div>
            </div>
            <div style="display: flex; gap: 8px; justify-content: flex-end; margin-top: 16px;">
                <button id="confirmCancelBtn" type="button" style="
                    padding: 8px 16px;
                    border-radius: 6px;
                    border: 1px solid rgba(255,255,255,0.3);
                    background: rgba(255,255,255,0.08);
                    color: #fff;
                    cursor: pointer;
                    font-weight: 500;
                    font-size: 12px;
                    transition: all 0.2s ease;
                ">Cancel</button>
                <button id="confirmOkBtn" type="button" style="
                    padding: 8px 16px;
                    border-radius: 6px;
                    border: 1px solid rgba(255,255,255,0.3);
                    background: rgba(239, 68, 68, 0.2);
                    color: #fff;
                    cursor: pointer;
                    font-weight: 500;
                    font-size: 12px;
                    transition: all 0.2s ease;
                ">Confirm</button>
            </div>
        `;
        
        overlay.appendChild(modal);
        document.body.appendChild(overlay);
        
        // Handle button clicks
        const okBtn = modal.querySelector('#confirmOkBtn');
        const cancelBtn = modal.querySelector('#confirmCancelBtn');
        
        okBtn.addEventListener('click', () => {
            overlay.remove();
            if (onConfirm) onConfirm();
        });
        
        cancelBtn.addEventListener('click', () => {
            overlay.remove();
            if (onCancel) onCancel();
        });
        
        // Close on overlay click
        overlay.addEventListener('click', (e) => {
            if (e.target === overlay) {
                overlay.remove();
                if (onCancel) onCancel();
            }
        });
        
        // Focus confirm button
        okBtn.focus();
    }
    
    // Initialize the page
    init();
});

// Search functionality - Using header search box
document.addEventListener('DOMContentLoaded', function() {
  const searchInput = document.querySelector('.toolbar .search input');
  if (searchInput) {
    searchInput.addEventListener('input', function(e) {
      const searchTerm = e.target.value.toLowerCase().trim();
      const tableBody = document.getElementById('reports-table-body');
      const rows = tableBody ? tableBody.querySelectorAll('.seller-table-row') : [];
      let visibleCount = 0;
      
      rows.forEach((row) => {
        // Get all text from data attributes
        const name = (row.dataset.name || '').toLowerCase();
        const email = (row.dataset.reportedEmail || '').toLowerCase();
        const reason = (row.dataset.reason || row.dataset.reasons || '').toLowerCase();
        const reporter = (row.dataset.reporterNames || row.dataset.reporterName || '').toLowerCase();
        
        // Search across all relevant fields - if no search term, show all
        let matches = !searchTerm;
        
        if (searchTerm) {
          matches = name.includes(searchTerm) || 
                   email.includes(searchTerm) || 
                   reason.includes(searchTerm) || 
                   reporter.includes(searchTerm);
        }
        
        if (matches) {
          row.style.setProperty('display', '', 'important');
          visibleCount++;
        } else {
          row.style.setProperty('display', 'none', 'important');
        }
      });
      
      // Update empty state
      const emptyState = document.getElementById('reports-empty-state');
      if (emptyState) {
        if (visibleCount === 0) {
          emptyState.style.display = 'flex';
          emptyState.innerHTML = searchTerm ? 
            '<span>No results found for "' + searchTerm + '"</span>' :
            '<span>No reported accounts found.</span>';
        } else {
          emptyState.style.display = 'none';
        }
      }
    });
  }
});
