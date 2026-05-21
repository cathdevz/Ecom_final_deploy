/**
 * Seller Orders Real-Time Status Updates
 * Auto-refreshes seller's orders when rider accepts/updates order status
 * Shows instant visual feedback on status changes
 * Intelligently polls all important tabs to catch status transitions
 */

// Configuration
const SELLER_ORDERS_STATUS_CONFIG = {
    pollInterval: 1000, // 1 second for instant updates
    broadcastChannel: 'seller_orders_status_update',
    enableLogging: true
};

// Seller Orders Status Update Engine
class SellerOrdersStatusUpdate {
    constructor() {
        this.config = SELLER_ORDERS_STATUS_CONFIG;
        this.pollingActive = false;
        this.bc = null;
        this.lastOrderStates = {};
        // All tabs that can have status changes
        this.monitoredTabs = ['', 'pending', 'ready', 'in-transit', 'delivered', 'completed', 'cancelled'];
        this.pollIndex = 0;
        
        this.log('Initializing Seller Orders Status Update');
    }

    log(message) {
        if (this.config.enableLogging) {
            console.log(`[seller-orders-update] ${message}`);
        }
    }

    init() {
        this.log('Init: Setting up seller orders status updates');
        
        // Setup BroadcastChannel
        try {
            this.bc = new BroadcastChannel(this.config.broadcastChannel);
            this.bc.addEventListener('message', (event) => {
                this.handleBroadcast(event.data);
            });
            this.log('BroadcastChannel ready');
        } catch (e) {
            this.log(`BroadcastChannel unavailable: ${e.message}`);
        }

        // Start polling
        this.startPolling();

        // Page visibility
        document.addEventListener('visibilitychange', () => {
            if (document.hidden) {
                this.log('Page hidden - pausing polling');
                this.stopPolling();
            } else {
                this.log('Page visible - resuming polling');
                this.startPolling();
            }
        });

        // Unload
        window.addEventListener('beforeunload', () => {
            this.stopPolling();
            if (this.bc) this.bc.close();
        });

        this.log('Initialization complete');
    }

    handleBroadcast(data) {
        if (!data || !data.type) return;

        this.log(`Broadcast received: ${data.type}`);

        if (data.type === 'seller_orders_status_changed') {
            // Refresh the currently active tab
            const activeTab = document.querySelector('.order-tabs .tab.is-active');
            const currentStatus = activeTab ? activeTab.getAttribute('data-status') : '';
            
            if (window.loadOrders) {
                this.log(`[Broadcast] Refreshing active tab - status: ${currentStatus}`);
                window.loadOrders(currentStatus);
            }
        }
    }

    startPolling() {
        if (this.pollingActive) return;
        this.log('Starting polling...');
        this.pollingActive = true;
        this.poll();
    }

    stopPolling() {
        if (!this.pollingActive) return;
        this.log('Stopping polling');
        this.pollingActive = false;
    }

    poll() {
        if (!this.pollingActive) return;

        // Get the currently active tab
        const activeTab = document.querySelector('.order-tabs .tab.is-active');
        const activeStatus = activeTab ? activeTab.getAttribute('data-status') : '';

        // If no active tab found, skip this poll
        if (activeStatus === null || activeStatus === undefined) {
            setTimeout(() => this.poll(), this.config.pollInterval);
            return;
        }

        // Always poll the currently active tab
        this.pollStatus(activeStatus);

        // Also poll related tabs that might have received the order (for visual sync)
        // If viewing pending, also check ready (when items are marked ready)
        if (activeStatus === 'pending' || activeStatus === '') {
            this.pollStatus('ready');
        }
        // If viewing ready, also check in-transit (when rider picks up)
        if (activeStatus === 'ready') {
            this.pollStatus('in-transit');
        }

        // Schedule next poll
        setTimeout(() => this.poll(), this.config.pollInterval);
    }

    pollStatus(status) {
        // Skip if already waiting on this request
        const requestKey = `seller_${status}`;
        
        this.log(`Polling status: "${status}"`);
        
        fetch(`/api/seller/orders?status=${encodeURIComponent(status)}`, {
            method: 'GET',
            headers: { 'Accept': 'application/json' },
            credentials: 'same-origin'
        })
            .then(res => res.json())
            .then(data => {
                if (Array.isArray(data)) {
                    const stateHash = JSON.stringify(data);
                    const stateKey = requestKey;
                    
                    // Check if orders changed for this status
                    const previousHash = this.lastOrderStates[stateKey];
                    if (stateHash !== previousHash) {
                        this.log(`✓ CHANGE DETECTED in "${status}" tab: ${data.length} orders`);
                        this.lastOrderStates[stateKey] = stateHash;
                        
                        // Get the currently active tab
                        const activeTab = document.querySelector('.order-tabs .tab.is-active');
                        const activeStatus = activeTab ? activeTab.getAttribute('data-status') : '';
                        
                        // Only refresh UI if this is the active tab
                        if (status === activeStatus) {
                            if (window.loadOrders && typeof window.loadOrders === 'function') {
                                this.log(`  → Auto-refreshing ACTIVE orders list`);
                                window.loadOrders(activeStatus);
                            }
                        }
                        
                        // Broadcast to other tabs so they also refresh if needed
                        this.broadcast({
                            type: 'seller_orders_status_changed',
                            status: status,
                            orderCount: data.length,
                            timestamp: Date.now()
                        });
                    }
                }
            })
            .catch(err => this.log(`✗ Poll error for "${status}": ${err.message}`));
    }

    broadcast(message) {
        if (!this.bc) return;
        try {
            this.bc.postMessage(message);
            this.log(`  📢 Broadcast sent to other tabs`);
        } catch (e) {
            this.log(`Broadcast error: ${e.message}`);
        }
    }

    // Manual refresh trigger
    refreshNow(status = null) {
        const activeTab = document.querySelector('.order-tabs .tab.is-active');
        const targetStatus = status || (activeTab ? activeTab.getAttribute('data-status') : '');
        
        this.log(`Manual refresh triggered for: "${targetStatus}"`);
        if (window.loadOrders) {
            window.loadOrders(targetStatus);
        }
        
        // Broadcast
        this.broadcast({
            type: 'seller_orders_status_changed',
            status: targetStatus,
            timestamp: Date.now()
        });
    }
}

// Global instance
let sellerOrdersStatusUpdate = null;

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', () => {
    // Only initialize if this is a seller page
    if (window.location.pathname.includes('/seller')) {
        console.log('[seller-orders-update] DOM ready, initializing for seller');
        if (!sellerOrdersStatusUpdate) {
            sellerOrdersStatusUpdate = new SellerOrdersStatusUpdate();
            sellerOrdersStatusUpdate.init();
        }
    }
});

// Global API
window.refreshSellerOrdersNow = (status = null) => {
    if (sellerOrdersStatusUpdate) {
        sellerOrdersStatusUpdate.refreshNow(status);
    }
};

console.log('[seller-orders-update] Script loaded');
