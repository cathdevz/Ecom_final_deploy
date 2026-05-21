/**
 * Seller Order Status Realtime Updates
 * Auto-updates seller's order list when rider accepts/updates order status
 * Seller sees order status changes (pending → accepted → picked-up → delivered) in real-time
 */

// Configuration
const SELLER_ORDER_STATUS_CONFIG = {
    pollInterval: 3000, // Poll every 3 seconds
    broadcastChannel: 'seller_orders_status_broadcast'
};

// State management
class SellerOrderStatusRealtime {
    constructor() {
        this.config = SELLER_ORDER_STATUS_CONFIG;
        this.lastOrdersHash = '';
        this.pollingActive = false;
        this.bc = null;
        
        console.log('[seller-order-status] Initializing...');
    }

    init() {
        console.log('[seller-order-status] Init: Setting up seller order status realtime');
        
        // Setup BroadcastChannel for cross-tab updates
        try {
            this.bc = new BroadcastChannel(this.config.broadcastChannel);
            this.bc.addEventListener('message', (event) => {
                console.log('[seller-order-status] Broadcast message received:', event.data.type);
                if (event.data.type === 'seller_orders_updated') {
                    // Another tab updated orders, refresh current tab
                    const activeTab = document.querySelector('.order-tabs .tab.is-active');
                    const currentStatus = activeTab ? activeTab.getAttribute('data-status') : '';
                    if (currentStatus && window.loadOrders) {
                        console.log('[seller-order-status] Refreshing orders from broadcast');
                        window.loadOrders(currentStatus);
                    }
                }
            });
            console.log('[seller-order-status] BroadcastChannel ready');
        } catch (e) {
            console.warn('[seller-order-status] BroadcastChannel not available:', e.message);
        }

        // Start polling
        this.startPolling();

        // Setup page visibility listener
        document.addEventListener('visibilitychange', () => {
            if (document.hidden) {
                console.log('[seller-order-status] Page hidden, pausing polling');
                this.stopPolling();
            } else {
                console.log('[seller-order-status] Page visible, resuming polling');
                this.startPolling();
            }
        });

        // Setup unload handler
        window.addEventListener('beforeunload', () => {
            this.stopPolling();
            if (this.bc) this.bc.close();
        });

        console.log('[seller-order-status] Initialization complete');
    }

    startPolling() {
        if (this.pollingActive) return;
        console.log('[seller-order-status] Starting polling...');
        this.pollingActive = true;
        this.poll();
    }

    stopPolling() {
        if (!this.pollingActive) return;
        console.log('[seller-order-status] Stopping polling');
        this.pollingActive = false;
    }

    poll() {
        if (!this.pollingActive) return;

        // Get current active tab status
        const activeTab = document.querySelector('.order-tabs .tab.is-active');
        const currentStatus = activeTab ? activeTab.getAttribute('data-status') : '';

        if (currentStatus) {
            console.log(`[seller-order-status] Polling for seller orders with status: ${currentStatus}`);
            
            fetch(`/api/seller/orders?status=${currentStatus}`, {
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
                            console.log(`[seller-order-status] Seller orders changed for status: ${currentStatus}`);
                            this.lastOrdersHash = ordersHash;
                            
                            // Refresh the orders list
                            if (window.loadOrders && typeof window.loadOrders === 'function') {
                                console.log('[seller-order-status] Refreshing seller orders list');
                                window.loadOrders(currentStatus);
                            }
                            
                            // Broadcast to other tabs
                            this.broadcastUpdate(currentStatus);
                        }
                    }
                })
                .catch(err => console.error('[seller-order-status] Poll error:', err))
                .finally(() => {
                    // Schedule next poll
                    if (this.pollingActive) {
                        setTimeout(() => this.poll(), this.config.pollInterval);
                    }
                });
        } else {
            // No active tab, schedule next check
            if (this.pollingActive) {
                setTimeout(() => this.poll(), this.config.pollInterval);
            }
        }
    }

    broadcastUpdate(status) {
        if (!this.bc) return;
        try {
            this.bc.postMessage({
                type: 'seller_orders_updated',
                status: status,
                timestamp: Date.now()
            });
            console.log('[seller-order-status] Broadcast sent for status:', status);
        } catch (e) {
            console.warn('[seller-order-status] Broadcast error:', e.message);
        }
    }
}

// Global instance
let sellerOrderStatusRT = null;

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    console.log('[seller-order-status] DOM ready, initializing');
    if (!sellerOrderStatusRT) {
        sellerOrderStatusRT = new SellerOrderStatusRealtime();
        sellerOrderStatusRT.init();
    }
});

// Listen for tab changes to update polling status
document.addEventListener('click', (e) => {
    const tab = e.target.closest('.order-tabs .tab');
    if (tab && sellerOrderStatusRT) {
        const status = tab.getAttribute('data-status');
        console.log('[seller-order-status] Tab changed to:', status);
        // Reset hash to force first refresh
        sellerOrderStatusRT.lastOrdersHash = '';
    }
});

console.log('[seller-order-status] Script loaded');
