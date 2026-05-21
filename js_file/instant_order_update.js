/**
 * Instant Order Status Update System
 * Immediate visual feedback when order status changes
 * Order disappears from old tab and appears in new tab instantly
 */

// Configuration
const INSTANT_UPDATE_CONFIG = {
    pollInterval: 1000, // Super fast: 1 second for instant feel
    broadcastChannel: 'instant_order_updates',
    enableLogging: true
};

// Instant Update Engine
class InstantOrderUpdateEngine {
    constructor() {
        this.config = INSTANT_UPDATE_CONFIG;
        this.pollingActive = false;
        this.bc = null;
        this.userType = this.detectUserType();
        this.lastOrderStates = {};
        this.updateCallbacks = [];
        
        this.log('Initializing Instant Order Update Engine');
    }

    log(message) {
        if (this.config.enableLogging) {
            console.log(`[instant-update] ${message}`);
        }
    }

    detectUserType() {
        const pathname = window.location.pathname;
        if (pathname.includes('/seller')) return 'seller';
        if (pathname.includes('/rider')) return 'rider';
        if (pathname.includes('/buyer')) return 'buyer';
        return 'unknown';
    }

    init() {
        this.log(`Init for user type: ${this.userType}`);
        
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
                this.stopPolling();
            } else {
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

        if (data.type === 'instant_status_change') {
            this.log(`Broadcast: Order ${data.orderId} status changed to ${data.newStatus}`);
            this.processStatusChange(data);
        }
    }

    processStatusChange(data) {
        // Immediately update UI for this specific order
        const activeTab = document.querySelector('.order-tabs .tab.is-active');
        const currentStatus = activeTab ? activeTab.getAttribute('data-status') : '';
        
        // If viewing the old status tab or new status tab, refresh
        if ((currentStatus === data.oldStatus || currentStatus === data.newStatus) && window.loadOrders) {
            this.log(`Processing status change - refreshing ${currentStatus} tab`);
            window.loadOrders(currentStatus);
            
            // Also refresh the other tab if it's ready
            setTimeout(() => {
                if (currentStatus !== data.newStatus) {
                    this.log(`Auto-refreshing new status tab: ${data.newStatus}`);
                    window.loadOrders(data.newStatus);
                }
            }, 500);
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

        // Poll API
        fetch(apiUrl, {
            method: 'GET',
            headers: { 'Accept': 'application/json' },
            credentials: 'same-origin'
        })
            .then(res => res.json())
            .then(data => {
                if (Array.isArray(data)) {
                    const stateKey = `${this.userType}_${currentStatus}`;
                    const newState = JSON.stringify(data);
                    const oldState = this.lastOrderStates[stateKey];
                    
                    if (newState !== oldState) {
                        this.log(`Orders changed for ${currentStatus}`);
                        this.lastOrderStates[stateKey] = newState;
                        
                        // Detect which orders changed
                        if (oldState) {
                            this.detectChanges(JSON.parse(oldState), data, currentStatus);
                        }
                        
                        // Refresh immediately
                        if (window.loadOrders) {
                            window.loadOrders(currentStatus);
                        }
                        
                        // Broadcast
                        this.broadcast({
                            type: 'orders_changed',
                            status: currentStatus,
                            userType: this.userType,
                            timestamp: Date.now()
                        });
                    }
                }
            })
            .catch(err => this.log(`Poll error: ${err.message}`))
            .finally(() => {
                if (this.pollingActive) {
                    setTimeout(() => this.poll(), this.config.pollInterval);
                }
            });
    }

    detectChanges(oldOrders, newOrders, status) {
        // Compare orders to detect what changed
        const oldIds = new Set(oldOrders.map(o => o.id || o.order_id));
        const newIds = new Set(newOrders.map(o => o.id || o.order_id));
        
        // Orders that disappeared (moved to another status)
        const removed = [...oldIds].filter(id => !newIds.has(id));
        if (removed.length > 0) {
            this.log(`Orders removed from ${status}: ${removed.join(', ')}`);
        }
        
        // New orders in this status
        const added = [...newIds].filter(id => !oldIds.has(id));
        if (added.length > 0) {
            this.log(`Orders added to ${status}: ${added.join(', ')}`);
            
            // Trigger callbacks for new orders
            this.updateCallbacks.forEach(cb => cb({ type: 'added', ids: added, status }));
        }
    }

    broadcast(message) {
        if (!this.bc) return;
        try {
            this.bc.postMessage(message);
        } catch (e) {
            this.log(`Broadcast error: ${e.message}`);
        }
    }

    // Register callback for order changes
    onChange(callback) {
        this.updateCallbacks.push(callback);
    }
}

// Global instance
let instantUpdateEngine = null;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    if (!instantUpdateEngine) {
        instantUpdateEngine = new InstantOrderUpdateEngine();
        instantUpdateEngine.init();
    }
});

// Global API
window.triggerInstantRefresh = (status = null) => {
    if (instantUpdateEngine && window.loadOrders) {
        const activeTab = document.querySelector('.order-tabs .tab.is-active');
        const targetStatus = status || (activeTab ? activeTab.getAttribute('data-status') : '');
        if (targetStatus) {
            instantUpdateEngine.log(`Manual instant refresh: ${targetStatus}`);
            window.loadOrders(targetStatus);
        }
    }
};

window.getInstantUserType = () => {
    return instantUpdateEngine ? instantUpdateEngine.userType : 'unknown';
};

console.log('[instant-update] Script loaded');
