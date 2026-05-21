/**
 * Real-Time Rider Orders Sync
 * Ultra-fast polling for riders to see new ready orders instantly
 * 500ms polling for true real-time feel
 */

class RealtimeRiderOrderSync {
    constructor() {
        this.pollInterval = 500; // 500ms - ULTRA FAST
        this.pollingActive = false;
        this.lastHash = null;
        this.debounceTimer = null;
        this.debounceDelay = 100; // 100ms debounce
        this.bc = null;
        
        this.log('🚀 Real-Time Rider Order Sync initialized');
    }

    log(msg) {
        console.log(`[rider-realtime-sync] ${msg}`);
    }

    init() {
        this.log('Starting ultra-fast rider order polling...');
        
        // Setup BroadcastChannel for cross-tab sync
        try {
            this.bc = new BroadcastChannel('rider_orders_realtime');
            this.bc.addEventListener('message', (event) => {
                if (event.data.type === 'rider_orders_changed') {
                    this.log('📡 Broadcast received - refreshing');
                    this.forceRefresh();
                }
            });
            this.log('BroadcastChannel ready');
        } catch (e) {
            this.log(`BroadcastChannel unavailable: ${e.message}`);
        }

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

        fetch(`/api/rider/orders?status=${encodeURIComponent(status)}&t=${Date.now()}`, {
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
                    
                    // Broadcast to other tabs
                    this.broadcast({
                        type: 'rider_orders_changed',
                        status: status,
                        orderCount: data.length,
                        timestamp: Date.now()
                    });
                    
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

    broadcast(message) {
        if (!this.bc) return;
        try {
            this.bc.postMessage(message);
            this.log('📢 Broadcast sent');
        } catch (e) {
            this.log(`Broadcast error: ${e.message}`);
        }
    }

    // Force immediate refresh
    forceRefresh() {
        this.log('💥 FORCE REFRESH triggered');
        this.lastHash = null;
        this.pollOrders();
    }
}

// Initialize on DOMContentLoaded
let realtimeRiderSync = null;
document.addEventListener('DOMContentLoaded', () => {
    if (window.location.pathname.includes('/rider')) {
        realtimeRiderSync = new RealtimeRiderOrderSync();
        realtimeRiderSync.init();
    }
});

// Global API
window.forceRiderOrderRefresh = () => {
    if (realtimeRiderSync) realtimeRiderSync.forceRefresh();
};

console.log('[rider-realtime-sync] Script loaded');
