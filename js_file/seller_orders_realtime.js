// Seller Real-time Orders Notifier
// Polls for new pending orders every 3 seconds
// Shows toast notifications and updates badge when new orders arrive

const SELLER_ORDERS_CONFIG = {
  pollInterval: 3000,              // 3 seconds - check for new orders frequently
  apiEndpoint: '/api/seller/new-orders',
  badgeId: 'new-orders-badge',
  storageKey: 'lastOrderCount',
  broadcastChannelName: 'seller_new_orders_update',
  notificationTimeout: 5000         // Show toast for 5 seconds
};

class SellerOrdersRealtime {
  constructor(config = {}) {
    this.config = { ...SELLER_ORDERS_CONFIG, ...config };
    this.lastCount = 0;
    this.pollTimeoutId = null;
    this.broadcastChannel = null;
    this.isInitialized = false;
    this.lastOrderIds = new Set();
    this.audioPlayed = false;
  }

  /**
   * Initialize the realtime order notifier
   */
  init() {
    if (this.isInitialized) return;
    
    console.log('[seller-orders-realtime] Initializing...');
    
    // Restore last count from localStorage
    try {
      const stored = localStorage.getItem(this.config.storageKey);
      if (stored) {
        const parsed = JSON.parse(stored);
        this.lastCount = parsed.count || 0;
        this.lastOrderIds = new Set(parsed.orderIds || []);
      }
    } catch (e) {
      console.warn('[seller-orders-realtime] Failed to restore state from localStorage:', e);
    }

    // Setup BroadcastChannel for cross-tab communication
    if (typeof BroadcastChannel !== 'undefined') {
      try {
        this.broadcastChannel = new BroadcastChannel(this.config.broadcastChannelName);
        this.broadcastChannel.onmessage = (event) => {
          if (event.data && event.data.type === 'order_update') {
            console.log('[seller-orders-realtime] Received cross-tab update:', event.data);
            this.lastCount = event.data.count;
            this.lastOrderIds = new Set(event.data.orderIds || []);
            this.updateBadgeUI();
          }
        };
      } catch (e) {
        console.warn('[seller-orders-realtime] BroadcastChannel not supported:', e);
      }
    }

    // Start polling
    this.startPolling();
    this.isInitialized = true;
    console.log('[seller-orders-realtime] Initialized successfully');
  }

  /**
   * Start the polling interval
   */
  startPolling() {
    console.log('[seller-orders-realtime] Starting poll interval:', this.config.pollInterval, 'ms');
    
    // Poll immediately on first load
    this.poll();
    
    // Then poll at regular intervals
    this.pollTimeoutId = setInterval(() => {
      this.poll();
    }, this.config.pollInterval);
  }

  /**
   * Stop the polling interval
   */
  stopPolling() {
    if (this.pollTimeoutId) {
      clearInterval(this.pollTimeoutId);
      this.pollTimeoutId = null;
      console.log('[seller-orders-realtime] Polling stopped');
    }
  }

  /**
   * Fetch new orders from API
   */
  async poll() {
    try {
      const response = await fetch(this.config.apiEndpoint, {
        method: 'GET',
        credentials: 'same-origin',
        cache: 'no-store',
        headers: {
          'Accept': 'application/json'
        }
      });

      if (!response.ok) {
        if (response.status === 401) {
          console.log('[seller-orders-realtime] Unauthorized, stopping polls');
          this.stopPolling();
        }
        return;
      }

      const data = await response.json();
      
      if (!data.ok) {
        console.warn('[seller-orders-realtime] API returned error:', data.error);
        return;
      }

      const newCount = data.count || 0;
      const orders = data.orders || [];
      const orderIds = orders.map(o => o.order_id);
      
      // Check if count increased (new orders arrived)
      if (newCount > this.lastCount) {
        const difference = newCount - this.lastCount;
        
        // Find truly new orders (not seen before)
        const newOrders = orders.filter(o => !this.lastOrderIds.has(o.order_id));
        
        if (newOrders.length > 0) {
          console.log('[seller-orders-realtime] New orders detected!', newOrders);
          
          // Show notification for first new order
          const firstNewOrder = newOrders[0];
          this.showNotification(
            `New Order #${firstNewOrder.order_no}`,
            `${firstNewOrder.full_name} ordered ${firstNewOrder.item_count} item(s)`,
            firstNewOrder
          );
          
          // Play sound notification
          this.playNotificationSound();
          
          // Auto-refresh orders list if on seller orders page
          if (typeof loadOrders === 'function') {
            console.log('[seller-orders-realtime] Calling loadOrders() to refresh UI');
            // Get the current active tab's status
            const activeTab = document.querySelector('.order-tabs .tab.is-active');
            const currentStatus = activeTab ? (activeTab.getAttribute('data-status') || '') : '';
            // Refresh with current filter
            loadOrders(currentStatus);
          }
        }
      }
      
      // Update state
      this.lastCount = newCount;
      this.lastOrderIds = new Set(orderIds);
      this.updateBadgeUI();
      
      // Persist to localStorage
      this.saveState();
      
      // Broadcast to other tabs
      this.broadcastUpdate();
      
    } catch (error) {
      console.error('[seller-orders-realtime] Poll error:', error);
    }
  }

  /**
   * Update the badge UI with current count
   */
  updateBadgeUI() {
    try {
      const badgeEl = document.getElementById(this.config.badgeId);
      if (badgeEl) {
        if (this.lastCount > 0) {
          badgeEl.textContent = this.lastCount > 99 ? '99+' : this.lastCount;
          badgeEl.style.display = 'inline-block';
          badgeEl.classList.add('pulse');
        } else {
          badgeEl.style.display = 'none';
          badgeEl.classList.remove('pulse');
        }
      }
    } catch (e) {
      console.warn('[seller-orders-realtime] Failed to update badge:', e);
    }
  }

  /**
   * Show a toast notification for new order
   */
  showNotification(title, message, orderData = null) {
    try {
      // Remove any existing notification
      const existing = document.querySelector('.seller-order-notification-toast');
      if (existing) existing.remove();
      
      // Create notification container
      const notification = document.createElement('div');
      notification.className = 'seller-order-notification-toast';
      notification.innerHTML = `
        <div class="notification-content">
          <div class="notification-icon">
            <i class="bi bi-box-seam"></i>
          </div>
          <div class="notification-text">
            <div class="notification-title">${title}</div>
            <div class="notification-message">${message}</div>
            ${orderData ? `<div class="notification-time">${new Date(orderData.created_at).toLocaleTimeString()}</div>` : ''}
          </div>
          <button class="notification-close" type="button">
            <i class="bi bi-x"></i>
          </button>
        </div>
      `;
      
      document.body.appendChild(notification);
      
      // Trigger animation
      setTimeout(() => {
        notification.classList.add('show');
      }, 10);
      
      // Close button handler
      const closeBtn = notification.querySelector('.notification-close');
      if (closeBtn) {
        closeBtn.addEventListener('click', () => {
          notification.classList.remove('show');
          setTimeout(() => {
            notification.remove();
            // Hide badge when notification is closed manually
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
            // Hide badge when notification auto-dismisses
            this.hideBadgeAfterNotification();
          }, 300);
        }
      }, this.config.notificationTimeout);
      
    } catch (e) {
      console.warn('[seller-orders-realtime] Failed to show notification:', e);
    }
  }

  /**
   * Hide the badge after notification disappears
   */
  hideBadgeAfterNotification() {
    try {
      const badgeEl = document.getElementById(this.config.badgeId);
      if (badgeEl) {
        badgeEl.style.display = 'none';
        badgeEl.classList.remove('pulse');
        console.log('[seller-orders-realtime] Badge hidden after notification');
      }
    } catch (e) {
      console.warn('[seller-orders-realtime] Failed to hide badge:', e);
    }
  }

  /**
   * Play notification sound
   */
  playNotificationSound() {
    try {
      if (this.audioPlayed) return; // Prevent multiple sounds in quick succession
      this.audioPlayed = true;
      setTimeout(() => { this.audioPlayed = false; }, 2000);
      
      // Use Web Audio API to create a simple beep
      const audioContext = new (window.AudioContext || window.webkitAudioContext)();
      const oscillator = audioContext.createOscillator();
      const gainNode = audioContext.createGain();
      
      oscillator.connect(gainNode);
      gainNode.connect(audioContext.destination);
      
      // Two beeps for order notification
      oscillator.frequency.value = 800;
      oscillator.type = 'sine';
      
      gainNode.gain.setValueAtTime(0.3, audioContext.currentTime);
      gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.1);
      
      oscillator.start(audioContext.currentTime);
      oscillator.stop(audioContext.currentTime + 0.1);
      
      // Second beep
      const oscillator2 = audioContext.createOscillator();
      oscillator2.connect(gainNode);
      oscillator2.frequency.value = 900;
      oscillator2.type = 'sine';
      
      gainNode.gain.setValueAtTime(0.3, audioContext.currentTime + 0.15);
      gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.25);
      
      oscillator2.start(audioContext.currentTime + 0.15);
      oscillator2.stop(audioContext.currentTime + 0.25);
      
      console.log('[seller-orders-realtime] Notification sound played');
    } catch (e) {
      console.warn('[seller-orders-realtime] Failed to play sound:', e);
    }
  }

  /**
   * Save current state to localStorage
   */
  saveState() {
    try {
      const state = {
        count: this.lastCount,
        orderIds: Array.from(this.lastOrderIds),
        timestamp: Date.now()
      };
      localStorage.setItem(this.config.storageKey, JSON.stringify(state));
    } catch (e) {
      console.warn('[seller-orders-realtime] Failed to save state:', e);
    }
  }

  /**
   * Broadcast update to other tabs
   */
  broadcastUpdate() {
    try {
      if (this.broadcastChannel) {
        this.broadcastChannel.postMessage({
          type: 'order_update',
          count: this.lastCount,
          orderIds: Array.from(this.lastOrderIds),
          timestamp: Date.now()
        });
      }
    } catch (e) {
      console.warn('[seller-orders-realtime] Failed to broadcast:', e);
    }
  }

  /**
   * Manual immediate update (call from other places)
   */
  async updateNow() {
    console.log('[seller-orders-realtime] Manual update requested');
    await this.poll();
  }
}

// Initialize on DOM ready
let sellerOrdersRealtimeInstance = null;

document.addEventListener('DOMContentLoaded', function() {
  console.log('[seller-orders-realtime] DOM Content Loaded');
  sellerOrdersRealtimeInstance = new SellerOrdersRealtime();
  sellerOrdersRealtimeInstance.init();
});

// Global API for manual calls
window.updateSellerOrdersNow = function() {
  if (sellerOrdersRealtimeInstance) {
    return sellerOrdersRealtimeInstance.updateNow();
  }
};

window.getSellerOrdersCount = function() {
  if (sellerOrdersRealtimeInstance) {
    return sellerOrdersRealtimeInstance.lastCount;
  }
  return 0;
};

// Cleanup on page unload
window.addEventListener('beforeunload', function() {
  if (sellerOrdersRealtimeInstance) {
    sellerOrdersRealtimeInstance.stopPolling();
  }
});
