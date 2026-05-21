/**
 * Real-Time Order Synchronization Engine
 * Ultra-fast polling system that keeps seller orders INSTANTLY in sync
 * Detects ANY change in order data and refreshes immediately
 * Uses aggressive 500ms polling for true real-time feel
 */

class RealtimeOrderSync {
    constructor() {
        this.pollInterval = 500; // 500ms - ULTRA FAST
        this.pollingActive = false;
        this.lastHash = null;
        this.debounceTimer = null;
        this.debounceDelay = 100; // 100ms debounce
        
        this.log('🚀 Real-Time Order Sync initialized');
    }

    log(msg) {
        console.log(`[realtime-sync] ${msg}`);
    }

    init() {
        this.log('Starting ultra-fast real-time polling...');
        this.startPolling();
        
        // Page visibility
        document.addEventListener('visibilitychange', () => {
            if (document.hidden) {
                this.log('Page hidden - pausing');
                this.stopPolling();
            } else {
                this.log('Page visible - resuming');
                this.startPolling();
            }
        });

        // When user clicks a tab, immediately poll
        document.addEventListener('click', (e) => {
            if (e.target.closest('.order-tabs .tab')) {
                this.log('🔄 Tab clicked - immediate poll');
                setTimeout(() => this.pollOrders(), 50);
            }
        });

        this.log('Init complete');
    }

    startPolling() {
        if (this.pollingActive) return;
        this.pollingActive = true;
        this.pollOrders();
    }

    stopPolling() {
        this.pollingActive = false;
        if (this.debounceTimer) clearTimeout(this.debounceTimer);
    }

    pollOrders() {
        if (!this.pollingActive) return;

        // Get active tab
        const activeTab = document.querySelector('.order-tabs .tab.is-active');
        if (!activeTab) {
            setTimeout(() => this.pollOrders(), this.pollInterval);
            return;
        }

        const status = activeTab.getAttribute('data-status') || '';
        this.log(`⏱️ Polling "${status}" tab...`);

        fetch(`/api/seller/orders?status=${encodeURIComponent(status)}&t=${Date.now()}`, {
            method: 'GET',
            headers: {
                'Accept': 'application/json',
                'Cache-Control': 'no-cache, no-store, must-revalidate'
            },
            credentials: 'same-origin'
        })
            .then(res => res.json())
            .then(data => {
                if (!Array.isArray(data)) {
                    this.log('✗ Invalid response');
                    return;
                }

                // Create hash of orders
                const currentHash = JSON.stringify(data);
                
                if (this.lastHash !== currentHash) {
                    this.log(`✅ CHANGE DETECTED! Orders: ${data.length}`);
                    this.lastHash = currentHash;
                    
                    // Debounce the refresh to avoid duplicate calls
                    if (this.debounceTimer) clearTimeout(this.debounceTimer);
                    this.debounceTimer = setTimeout(() => {
                        if (window.loadOrders) {
                            this.log(`  🔄 Refreshing UI for "${status}"`);
                            window.loadOrders(status);
                        }
                    }, this.debounceDelay);
                }
            })
            .catch(err => this.log(`✗ Poll error: ${err.message}`))
            .finally(() => {
                if (this.pollingActive) {
                    setTimeout(() => this.pollOrders(), this.pollInterval);
                }
            });
    }

    // Force immediate refresh
    forceRefresh() {
        this.log('💥 FORCE REFRESH triggered');
        this.lastHash = null;
        this.pollOrders();
    }
}

// Initialize on DOMContentLoaded
let realtimeSync = null;
document.addEventListener('DOMContentLoaded', () => {
    if (window.location.pathname.includes('/seller')) {
        realtimeSync = new RealtimeOrderSync();
        realtimeSync.init();
    }
});

// Global API
window.forceOrderRefresh = () => {
    if (realtimeSync) realtimeSync.forceRefresh();
};

console.log('[realtime-sync] Script loaded');
