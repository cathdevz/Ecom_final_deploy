/**
 * Rider Orders Real-Time System
 * Polls for new available orders and auto-refreshes the orders list
 * Features: 3-second polling, toast notifications, badge counter, cross-tab sync
 */

// Configuration
const RIDER_ORDERS_CONFIG = {
    pollInterval: 3000, // Poll every 3 seconds
    notificationTimeout: 5000, // Show notification for 5 seconds
    badgeId: 'new-rider-orders-badge',
    storageKey: 'rider_orders_state',
    broadcastChannel: 'rider_orders_broadcast'
};

// State management
class RiderOrdersRealtime {
    constructor() {
        this.config = RIDER_ORDERS_CONFIG;
        this.lastOrderCount = 0;
        this.pollingActive = false;
        this.bc = null;
        this.notificationSound = null;
        
        console.log('[rider-orders-realtime] Initializing...');
    }

    init() {
        console.log('[rider-orders-realtime] Init: Setting up real-time system');
        
        // Setup BroadcastChannel for cross-tab communication
        try {
            this.bc = new BroadcastChannel(this.config.broadcastChannel);
            this.bc.addEventListener('message', (event) => {
                console.log('[rider-orders-realtime] BroadcastChannel message:', event.data);
                if (event.data.type === 'new_orders') {
                    this.lastOrderCount = event.data.count;
                    this.updateBadgeUI();
                    if (window.loadOrders && typeof window.loadOrders === 'function') {
                        window.loadOrders('available');
                    }
                }
            });
            console.log('[rider-orders-realtime] BroadcastChannel ready');
        } catch (e) {
            console.warn('[rider-orders-realtime] BroadcastChannel not available:', e.message);
        }

        // Load saved state
        this.loadState();

        // Start polling
        this.startPolling();

        // Setup page visibility listener to pause/resume polling
        document.addEventListener('visibilitychange', () => {
            if (document.hidden) {
                console.log('[rider-orders-realtime] Page hidden, pausing polling');
                this.stopPolling();
            } else {
                console.log('[rider-orders-realtime] Page visible, resuming polling');
                this.startPolling();
            }
        });

        // Setup unload handler
        window.addEventListener('beforeunload', () => {
            this.stopPolling();
            if (this.bc) this.bc.close();
        });

        console.log('[rider-orders-realtime] Initialization complete');
    }

    startPolling() {
        if (this.pollingActive) return;
        console.log('[rider-orders-realtime] Starting polling...');
        this.pollingActive = true;
        this.poll();
    }

    stopPolling() {
        if (!this.pollingActive) return;
        console.log('[rider-orders-realtime] Stopping polling');
        this.pollingActive = false;
    }

    poll() {
        if (!this.pollingActive) return;

        fetch('/api/rider/new-orders', {
            method: 'GET',
            headers: { 'Accept': 'application/json' },
            credentials: 'same-origin'
        })
            .then(res => res.json())
            .then(data => {
                if (data.ok) {
                    const newCount = data.count || 0;
                    console.log(`[rider-orders-realtime] Poll result: ${newCount} available orders`);

                    // Detect new orders
                    if (newCount > this.lastOrderCount) {
                        const newOrders = newCount - this.lastOrderCount;
                        console.log(`[rider-orders-realtime] New orders detected: +${newOrders}`);
                        
                        this.lastOrderCount = newCount;
                        this.updateBadgeUI();
                        
                        // Show notification
                        const title = newOrders === 1 ? 'New Order Available!' : `${newOrders} New Orders Available!`;
                        const message = 'Fresh deliveries ready for pickup!';
                        this.showNotification(title, message, data.orders);
                        
                        // Play sound
                        this.playNotificationSound();
                        
                        // Auto-refresh orders list if on "available" tab
                        const activeTab = document.querySelector('.order-tabs .tab.is-active');
                        if (activeTab && activeTab.getAttribute('data-status') === 'available') {
                            if (window.loadOrders && typeof window.loadOrders === 'function') {
                                console.log('[rider-orders-realtime] Auto-refreshing available orders');
                                window.loadOrders('available');
                            }
                        }
                        
                        // Broadcast to other tabs
                        this.broadcastUpdate(newCount);
                        
                        // Save state
                        this.saveState();
                    }
                }
            })
            .catch(err => console.error('[rider-orders-realtime] Poll error:', err))
            .finally(() => {
                // Schedule next poll
                if (this.pollingActive) {
                    setTimeout(() => this.poll(), this.config.pollInterval);
                }
            });
    }

    updateBadgeUI() {
        const badgeEl = document.getElementById(this.config.badgeId);
        if (!badgeEl) return;

        if (this.lastOrderCount > 0) {
            badgeEl.textContent = this.lastOrderCount;
            badgeEl.style.display = 'inline-flex';
            badgeEl.classList.add('pulse');
            console.log(`[rider-orders-realtime] Badge updated: ${this.lastOrderCount}`);
        } else {
            badgeEl.style.display = 'none';
            badgeEl.classList.remove('pulse');
        }
    }

    showNotification(title, message, orderData = null) {
        console.log('[rider-orders-realtime] Showing notification:', title);
        
        // Remove existing notification
        const existing = document.querySelector('.rider-order-notification-toast');
        if (existing) existing.remove();

        // Create notification element
        const notification = document.createElement('div');
        notification.className = 'rider-order-notification-toast';
        notification.innerHTML = `
            <div class="notification-content">
                <div class="notification-icon">
                    <i class="bi bi-bicycle"></i>
                </div>
                <div class="notification-text">
                    <div class="notification-title">${title}</div>
                    <div class="notification-message">${message}</div>
                </div>
                <button type="button" class="notification-close" aria-label="Close">
                    <i class="bi bi-x"></i>
                </button>
            </div>
        `;
        document.body.appendChild(notification);

        // Trigger animation
        setTimeout(() => notification.classList.add('show'), 10);

        // Close button handler
        const closeBtn = notification.querySelector('.notification-close');
        if (closeBtn) {
            closeBtn.addEventListener('click', () => {
                notification.classList.remove('show');
                setTimeout(() => {
                    notification.remove();
                    this.hideBadgeAfterNotification();
                }, 300);
            });
        }

        // Auto-hide after timeout
        setTimeout(() => {
            if (notification.parentNode) {
                notification.classList.remove('show');
                setTimeout(() => {
                    notification.remove();
                    this.hideBadgeAfterNotification();
                }, 300);
            }
        }, this.config.notificationTimeout);
    }

    hideBadgeAfterNotification() {
        const badgeEl = document.getElementById(this.config.badgeId);
        if (badgeEl) {
            badgeEl.style.display = 'none';
            badgeEl.classList.remove('pulse');
            console.log('[rider-orders-realtime] Badge hidden after notification');
        }
    }

    playNotificationSound() {
        try {
            if (this.notificationSound) {
                this.notificationSound.play().catch(() => {});
                return;
            }

            const audioContext = new (window.AudioContext || window.webkitAudioContext)();
            const now = audioContext.currentTime;

            // Create oscillator for beep sound
            const osc1 = audioContext.createOscillator();
            const osc2 = audioContext.createOscillator();
            const gainNode = audioContext.createGain();

            // Setup first beep
            osc1.frequency.value = 800;
            osc1.type = 'sine';
            osc1.connect(gainNode);

            // Setup second beep
            osc2.frequency.value = 1000;
            osc2.type = 'sine';
            osc2.connect(gainNode);

            gainNode.connect(audioContext.destination);
            gainNode.gain.setValueAtTime(0.2, now);
            gainNode.gain.exponentialRampToValueAtTime(0.01, now + 0.2);

            osc1.start(now);
            osc1.stop(now + 0.1);
            
            osc2.start(now + 0.15);
            osc2.stop(now + 0.25);

            console.log('[rider-orders-realtime] Notification sound played');
        } catch (e) {
            console.warn('[rider-orders-realtime] Could not play sound:', e.message);
        }
    }

    broadcastUpdate(count) {
        if (!this.bc) return;
        try {
            this.bc.postMessage({
                type: 'new_orders',
                count: count,
                timestamp: Date.now()
            });
            console.log('[rider-orders-realtime] Broadcast sent');
        } catch (e) {
            console.warn('[rider-orders-realtime] Broadcast error:', e.message);
        }
    }

    saveState() {
        try {
            const state = {
                lastOrderCount: this.lastOrderCount,
                timestamp: Date.now()
            };
            localStorage.setItem(this.config.storageKey, JSON.stringify(state));
            console.log('[rider-orders-realtime] State saved');
        } catch (e) {
            console.warn('[rider-orders-realtime] Could not save state:', e.message);
        }
    }

    loadState() {
        try {
            const stored = localStorage.getItem(this.config.storageKey);
            if (stored) {
                const state = JSON.parse(stored);
                this.lastOrderCount = state.lastOrderCount || 0;
                console.log('[rider-orders-realtime] State loaded:', state);
            }
        } catch (e) {
            console.warn('[rider-orders-realtime] Could not load state:', e.message);
        }
    }
}

// Global instance
let riderOrdersRT = null;

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    console.log('[rider-orders-realtime] DOM ready, initializing');
    if (!riderOrdersRT) {
        riderOrdersRT = new RiderOrdersRealtime();
        riderOrdersRT.init();
    }
});

// Global API functions
window.updateRiderOrdersNow = () => {
    if (riderOrdersRT) {
        console.log('[rider-orders-realtime] Manual update requested');
        riderOrdersRT.poll();
    }
};

window.getRiderOrdersCount = () => {
    return riderOrdersRT ? riderOrdersRT.lastOrderCount : 0;
};

console.log('[rider-orders-realtime] Script loaded');
