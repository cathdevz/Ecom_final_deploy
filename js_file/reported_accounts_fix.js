/**
 * Reported Accounts Management - Fixed Version
 * Displays all reported accounts from Supabase and allows banning
 */

document.addEventListener('DOMContentLoaded', function() {
    console.log('✅ Reported Accounts Module Loading...');
    
    const banEndpoint = '/super-admin/api/reported-accounts/ban';
    const bannedListEndpoint = '/super-admin/api/banned-accounts';
    const reportsEndpoint = '/super-admin/api/reported-accounts';
    
    let allReports = [];
    let currentTab = 'active';
    
    // Initialize
    init();
    
    function init() {
        console.log('🔄 Initializing reported accounts...');
        setupTabListeners();
        loadActiveReports();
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
            loadBannedAccounts();
        } else {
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
            return;
        }
        
        try {
            // Use SSR data first if available
            const ssrRows = document.querySelectorAll('#reports-table-body .seller-table-row[data-ssr="1"]');
            console.log(`📊 Found ${ssrRows.length} SSR rows`);
            
            if (ssrRows.length > 0) {
                console.log('✅ Using server-side rendered data');
                if (emptyState) emptyState.style.display = 'none';
                return;
            }
            
            // If no SSR data, load from API
            console.log('🌐 Loading from API...');
            fetch(reportsEndpoint, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                    'X-Requested-With': 'XMLHttpRequest'
                }
            })
            .then(response => {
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
                    if (emptyState) emptyState.style.display = 'flex';
                }
            })
            .catch(error => {
                console.error('❌ Error loading reports:', error);
                if (emptyState) emptyState.style.display = 'flex';
            });
            
        } catch (error) {
            console.error('❌ Error:', error);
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
            tableBody.innerHTML = '<div style="text-align: center; padding: 40px; color: #999;">No reported accounts found</div>';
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
    
    // Ban a reported account
    window.banReportedAccount = function(userId, reason, buttonEl) {
        if (!confirm(`Ban user #${userId}? Reports will be marked as reviewed.`)) {
            return;
        }
        
        const originalHtml = buttonEl.innerHTML;
        buttonEl.disabled = true;
        buttonEl.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Banning...';
        
        fetch(banEndpoint, {
            method: 'POST',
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
                buttonEl.closest('.seller-table-row').remove();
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
            buttonEl.disabled = false;
            buttonEl.innerHTML = originalHtml;
        });
    };
    
    // Load banned accounts
    function loadBannedAccounts() {
        console.log('📥 Loading banned accounts...');
        const tableBody = document.querySelector('#archiveBanContent tbody');
        
        if (!tableBody) {
            console.error('❌ Banned accounts table not found!');
            return;
        }
        
        tableBody.innerHTML = '<tr><td colspan="8" style="text-align: center; padding: 20px;">Loading...</td></tr>';
        
        fetch(bannedListEndpoint, {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
                'X-Requested-With': 'XMLHttpRequest'
            }
        })
        .then(response => {
            if (!response.ok) throw new Error(`HTTP ${response.status}`);
            return response.json();
        })
        .then(data => {
            console.log('📦 Banned accounts:', data);
            
            if (data.success && Array.isArray(data.data)) {
                displayBannedAccounts(data.data);
            } else {
                throw new Error('Invalid response format');
            }
        })
        .catch(error => {
            console.error('❌ Error loading banned accounts:', error);
            tableBody.innerHTML = `<tr><td colspan="8" style="text-align: center; padding: 20px; color: red;">Error: ${error.message}</td></tr>`;
        });
    }
    
    // Display banned accounts
    function displayBannedAccounts(accounts) {
        console.log(`📋 Displaying ${accounts.length} banned accounts`);
        const tableBody = document.querySelector('#archiveBanContent tbody');
        
        if (!tableBody) return;
        
        tableBody.innerHTML = '';
        
        if (accounts.length === 0) {
            tableBody.innerHTML = '<tr><td colspan="8" style="text-align: center; padding: 40px; color: #999;">No banned accounts found</td></tr>';
            return;
        }
        
        accounts.forEach(ban => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>
                    <div>
                        <strong>${escapeHtml(ban.user_display_name || 'Unknown')}</strong>
                        <div style="font-size: 12px; color: #666;">ID: ${ban.user_id}</div>
                    </div>
                </td>
                <td>${escapeHtml(ban.user_email || '')}</td>
                <td><span class="badge bg-secondary">${escapeHtml(ban.user_role || '')}</span></td>
                <td class="truncate">${escapeHtml(ban.reason || '')}</td>
                <td><span class="badge ${ban.ban_type === 'permanent' ? 'bg-danger' : 'bg-warning'}">${escapeHtml(ban.ban_type || '')}</span></td>
                <td>${formatDate(ban.created_at)}</td>
                <td><span class="badge bg-success">${escapeHtml(ban.status || 'active')}</span></td>
                <td>
                    <button class="btn btn-sm btn-warning" onclick="unbanUser(${ban.user_id}, '${escapeHtml(ban.user_display_name || 'User')}', this)">
                        <i class="bi bi-unlock"></i> Unban
                    </button>
                </td>
            `;
            tableBody.appendChild(row);
        });
        
        console.log(`✅ Rendered ${accounts.length} banned accounts`);
    }
    
    // Unban user
    window.unbanUser = function(userId, userName, buttonEl) {
        if (!confirm(`Unban ${userName}?`)) return;
        
        const originalHtml = buttonEl.innerHTML;
        buttonEl.disabled = true;
        buttonEl.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Unbanning...';
        
        fetch('/super-admin/api/banned-accounts/unban', {
            method: 'POST',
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
