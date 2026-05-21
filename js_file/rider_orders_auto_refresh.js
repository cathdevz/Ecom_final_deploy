/**
 * Rider Orders Auto-Refresh System
 * Auto-updates rider's current orders list when status changes
 * Works on: accepted, picked-up, delivered tabs
 */

// Configuration
const RIDER_AUTO_REFRESH_CONFIG = {
    pollInterval: 3000, // Poll every 3 seconds
    storagePollKey: 'rider_orders_poll_state',
    broadcastChannel: 'rider_orders_status_broadcast'
};

// State management
class RiderOrdersAutoRefresh {
    constructor() {
        this.config = RIDER_AUTO_REFRESH_CONFIG;
        this.lastOrdersHash = '';
        this.pollingActive = false;
        this.bc = null;
        
        console.log('[rider-auto-refresh] Initializing...');
    }

    init() {
        console.log('[rider-auto-refresh] Init: Setting up auto-refresh system');
        
        // Setup BroadcastChannel for cross-tab updates
        try {
            this.bc = new BroadcastChannel(this.config.broadcastChannel);
            this.bc.addEventListener('message', (event) => {
                console.log('[rider-auto-refresh] Broadcast message received:', event.data.type);
                if (event.data.type === 'orders_updated') {
                    // Another tab updated orders, refresh current tab
                    const activeTab = document.querySelector('.order-tabs .tab.is-active');
                    const currentStatus = activeTab ? activeTab.getAttribute('data-status') : '';
                    if (currentStatus && window.loadOrders) {
                        console.log('[rider-auto-refresh] Refreshing orders from broadcast');
                        window.loadOrders(currentStatus);
                    }
                }
            });
            console.log('[rider-auto-refresh] BroadcastChannel ready');
        } catch (e) {
            console.warn('[rider-auto-refresh] BroadcastChannel not available:', e.message);
        }

        // Start polling
        this.startPolling();

        // Setup page visibility listener
        document.addEventListener('visibilitychange', () => {
            if (document.hidden) {
                console.log('[rider-auto-refresh] Page hidden, pausing polling');
                this.stopPolling();
            } else {
                console.log('[rider-auto-refresh] Page visible, resuming polling');
                this.startPolling();
            }
        });

        // Setup unload handler
        window.addEventListener('beforeunload', () => {
            this.stopPolling();
            if (this.bc) this.bc.close();
        });

        console.log('[rider-auto-refresh] Initialization complete');
    }

    startPolling() {
        if (this.pollingActive) return;
        console.log('[rider-auto-refresh] Starting polling...');
        this.pollingActive = true;
        this.poll();
    }

    stopPolling() {
        if (!this.pollingActive) return;
        console.log('[rider-auto-refresh] Stopping polling');
        this.pollingActive = false;
    }

    poll() {
        if (!this.pollingActive) return;

        // Get current active tab status
        const activeTab = document.querySelector('.order-tabs .tab.is-active');
        const currentStatus = activeTab ? activeTab.getAttribute('data-status') : 'available';

        // Only poll when not on "available" tab (available orders change via other system)
        // Poll for: accepted, picked-up, delivered, completed
        const shouldPoll = currentStatus && ['accepted', 'picked-up', 'delivered', 'completed'].includes(currentStatus);

        if (shouldPoll) {
            console.log(`[rider-auto-refresh] Polling for status: ${currentStatus}`);
            
            fetch(`/api/rider/orders?status=${currentStatus}`, {
                method: 'GET',
                headers: { 'Accept': 'application/json' },
                credentials: 'same-origin'
            })
                .then(res => res.json())
                .then(data => {
                    if (Array.isArray(data)) {
                        // Create hash of current orders for comparison
                        const ordersHash = JSON.stringify(data);
                        
                        if (ordersHash !== this.lastOrdersHash) {
                            console.log(`[rider-auto-refresh] Orders changed for status: ${currentStatus}`);
                            this.lastOrdersHash = ordersHash;
                            
                            // Refresh the orders list
                            if (window.loadOrders && typeof window.loadOrders === 'function') {
                                console.log('[rider-auto-refresh] Refreshing orders list');
                                window.loadOrders(currentStatus);
                            }
                            
                            // Broadcast to other tabs
                            this.broadcastUpdate(currentStatus);
                        }
                    }
                })
                .catch(err => console.error('[rider-auto-refresh] Poll error:', err))
                .finally(() => {
                    // Schedule next poll
                    if (this.pollingActive) {
                        setTimeout(() => this.poll(), this.config.pollInterval);
                    }
                });
        } else {
            // Not polling, schedule next check
            if (this.pollingActive) {
                setTimeout(() => this.poll(), this.config.pollInterval);
            }
        }
    }

    broadcastUpdate(status) {
        if (!this.bc) return;
        try {
            this.bc.postMessage({
                type: 'orders_updated',
                status: status,
                timestamp: Date.now()
            });
            console.log('[rider-auto-refresh] Broadcast sent for status:', status);
        } catch (e) {
            console.warn('[rider-auto-refresh] Broadcast error:', e.message);
        }
    }
}

// Global instance
let riderAutoRefreshRT = null;

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    console.log('[rider-auto-refresh] DOM ready, initializing');
    if (!riderAutoRefreshRT) {
        riderAutoRefreshRT = new RiderOrdersAutoRefresh();
        riderAutoRefreshRT.init();
    }
});

// Listen for tab changes to update polling status
document.addEventListener('click', (e) => {
    const tab = e.target.closest('.order-tabs .tab');
    if (tab && riderAutoRefreshRT) {
        const status = tab.getAttribute('data-status');
        console.log('[rider-auto-refresh] Tab changed to:', status);
        // Reset hash to force first refresh
        riderAutoRefreshRT.lastOrdersHash = '';
    }
});

console.log('[rider-auto-refresh] Script loaded');
