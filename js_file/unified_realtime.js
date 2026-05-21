/**
 * Unified Real-Time System
 * Coordinates real-time updates across all user types (sellers, riders, buyers)
 * Single source of truth for order status changes
 */

// Unified Configuration
const UNIFIED_REALTIME_CONFIG = {
    pollInterval: 2000, // Faster: 2 seconds for instant feel
    broadcastChannel: 'unified_orders_broadcast',
    enableConsoleLogging: true
};

// Unified Real-Time Engine
class UnifiedRealtimeEngine {
    constructor() {
        this.config = UNIFIED_REALTIME_CONFIG;
        this.pollingActive = false;
        this.bc = null;
        this.userType = this.detectUserType(); // 'seller', 'rider', 'buyer'
        this.lastStateHash = {};
        
        this.log('Initializing Unified Real-Time Engine...');
    }

    log(message) {
        if (this.config.enableConsoleLogging) {
            console.log(`[unified-realtime] ${message}`);
        }
    }

    detectUserType() {
        // Detect which type of user is logged in
        const pathname = window.location.pathname;
        
        if (pathname.includes('/seller')) {
            return 'seller';
        } else if (pathname.includes('/rider')) {
            return 'rider';
        } else if (pathname.includes('/buyer') || pathname.includes('/orders') || pathname.includes('/cart')) {
            return 'buyer';
        }
        
        return 'unknown';
    }

    init() {
        this.log(`Initializing for user type: ${this.userType}`);
        
        // Setup BroadcastChannel for cross-tab coordination
        try {
            this.bc = new BroadcastChannel(this.config.broadcastChannel);
            this.bc.addEventListener('message', (event) => {
                this.handleBroadcastMessage(event.data);
            });
            this.log('BroadcastChannel ready');
        } catch (e) {
            this.log(`BroadcastChannel unavailable: ${e.message}`);
        }

        // Start polling
        this.startPolling();

        // Setup page visibility listener
        document.addEventListener('visibilitychange', () => {
            if (document.hidden) {
                this.log('Page hidden - pausing polling');
                this.stopPolling();
            } else {
                this.log('Page visible - resuming polling');
                this.startPolling();
            }
        });

        // Setup unload handler
        window.addEventListener('beforeunload', () => {
            this.stopPolling();
            if (this.bc) this.bc.close();
        });

        this.log('Initialization complete');
    }

    handleBroadcastMessage(data) {
        if (!data || !data.type) return;

        this.log(`Broadcast received: ${data.type} from ${data.userType}`);

        // Handle different broadcast types
        switch (data.type) {
            case 'order_updated':
                this.handleOrderUpdate(data);
                break;
            case 'tab_refresh':
                this.handleTabRefresh(data);
                break;
            case 'status_changed':
                this.handleStatusChange(data);
                break;
        }
    }

    handleOrderUpdate(data) {
        const activeTab = document.querySelector('.order-tabs .tab.is-active');
        const currentStatus = activeTab ? activeTab.getAttribute('data-status') : '';
        
        if (currentStatus && window.loadOrders) {
            this.log(`Order updated - refreshing ${currentStatus} tab`);
            window.loadOrders(currentStatus);
        }
    }

    handleTabRefresh(data) {
        const activeTab = document.querySelector('.order-tabs .tab.is-active');
        const currentStatus = activeTab ? activeTab.getAttribute('data-status') : '';
        
        if (currentStatus && window.loadOrders) {
            this.log(`Tab refresh requested - refreshing ${currentStatus}`);
            window.loadOrders(currentStatus);
        }
    }

    handleStatusChange(data) {
        const activeTab = document.querySelector('.order-tabs .tab.is-active');
        const currentStatus = activeTab ? activeTab.getAttribute('data-status') : '';
        
        if (currentStatus && window.loadOrders) {
            this.log(`Status changed to ${data.newStatus} - refreshing orders`);
            window.loadOrders(currentStatus);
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

        const activeTab = document.querySelector('.order-tabs .tab.is-active');
        const currentStatus = activeTab ? activeTab.getAttribute('data-status') : '';

        if (!currentStatus) {
            // No active tab, schedule next poll
            setTimeout(() => this.poll(), this.config.pollInterval);
            return;
        }

        // Build API URL based on user type
        let apiUrl = '';
        switch (this.userType) {
            case 'seller':
                apiUrl = `/api/seller/orders?status=${currentStatus}`;
                break;
            case 'rider':
                apiUrl = `/api/rider/orders?status=${currentStatus}`;
                break;
            case 'buyer':
                apiUrl = `/api/buyer/orders?status=${currentStatus}`;
                break;
        }

        if (!apiUrl) {
            setTimeout(() => this.poll(), this.config.pollInterval);
            return;
        }

        // Poll the appropriate API
        fetch(apiUrl, {
            method: 'GET',
            headers: { 'Accept': 'application/json' },
            credentials: 'same-origin'
        })
            .then(res => res.json())
            .then(data => {
                if (Array.isArray(data)) {
                    const stateHash = JSON.stringify(data);
                    
                    if (stateHash !== this.lastStateHash[currentStatus]) {
                        this.log(`Orders changed for status: ${currentStatus}`);
                        this.lastStateHash[currentStatus] = stateHash;
                        
                        // Refresh orders list
                        if (window.loadOrders && typeof window.loadOrders === 'function') {
                            window.loadOrders(currentStatus);
                        }
                        
                        // Broadcast to other tabs
                        this.broadcast({
                            type: 'order_updated',
                            status: currentStatus,
                            userType: this.userType,
                            timestamp: Date.now()
                        });
                    }
                }
            })
            .catch(err => this.log(`Poll error: ${err.message}`))
            .finally(() => {
                // Schedule next poll
                if (this.pollingActive) {
                    setTimeout(() => this.poll(), this.config.pollInterval);
                }
            });
    }

    broadcast(message) {
        if (!this.bc) return;
        try {
            this.bc.postMessage(message);
            this.log(`Broadcast sent: ${message.type}`);
        } catch (e) {
            this.log(`Broadcast error: ${e.message}`);
        }
    }

    // Manual trigger for immediate refresh
    triggerRefresh(status = null) {
        const activeTab = document.querySelector('.order-tabs .tab.is-active');
        const targetStatus = status || (activeTab ? activeTab.getAttribute('data-status') : '');
        
        if (targetStatus && window.loadOrders) {
            this.log(`Manual refresh triggered for: ${targetStatus}`);
            window.loadOrders(targetStatus);
            
            // Broadcast to other tabs
            this.broadcast({
                type: 'tab_refresh',
                status: targetStatus,
                userType: this.userType,
                timestamp: Date.now()
            });
        }
    }
}

// Initialize unified engine
let unifiedRealtimeEngine = null;

document.addEventListener('DOMContentLoaded', () => {
    console.log('[unified-realtime] DOM ready, initializing unified engine');
    if (!unifiedRealtimeEngine) {
        unifiedRealtimeEngine = new UnifiedRealtimeEngine();
        unifiedRealtimeEngine.init();
    }
});

// Global API
window.triggerRealtimeRefresh = (status = null) => {
    if (unifiedRealtimeEngine) {
        unifiedRealtimeEngine.triggerRefresh(status);
    }
};

window.getRealtimeUserType = () => {
    return unifiedRealtimeEngine ? unifiedRealtimeEngine.userType : 'unknown';
};

console.log('[unified-realtime] Script loaded');
