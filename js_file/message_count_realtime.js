/**
 * Realtime Message Count Updater
 * Provides realtime updates to the message count badge across all pages
 * Works for buyers, sellers, and riders
 */

(function() {
  'use strict';

  // Configuration
  const CONFIG = {
    // Poll interval in milliseconds (5 seconds)
    pollInterval: 5000,
    // API endpoint to get unread count
    apiEndpoint: '/api/unread-message-count',
    // Badge element ID
    badgeId: 'message-count',
    // Storage key for tracking last count
    storageKey: 'lastMessageCount',
    // BroadcastChannel name for cross-tab communication
    broadcastChannelName: 'message_count_updates'
  };

  // State
  let pollTimer = null;
  let lastCount = 0;
  let isFetching = false;

  /**
   * Update the message count badge UI
   */
  function updateBadgeUI(count) {
    const badge = document.getElementById(CONFIG.badgeId);
    if (!badge) return;

    count = Math.max(0, parseInt(count) || 0);

    if (count > 0) {
      badge.textContent = count;
      badge.style.display = 'block';
    } else {
      badge.textContent = '0';
      badge.style.display = 'none';
    }
  }

  /**
   * Broadcast count change to other tabs/windows
   */
  function broadcastCountChange(count) {
    if (typeof BroadcastChannel === 'undefined') return;

    try {
      const channel = new BroadcastChannel(CONFIG.broadcastChannelName);
      channel.postMessage({
        type: 'message_count_update',
        count: count,
        timestamp: Date.now()
      });
      channel.close();
    } catch (e) {
      console.error('[MessageCountRealtime] BroadcastChannel error:', e);
    }
  }

  /**
   * Save count to localStorage for cross-tab sync
   */
  function saveCountToStorage(count) {
    try {
      localStorage.setItem(CONFIG.storageKey, JSON.stringify({
        count: count,
        timestamp: Date.now()
      }));
    } catch (e) {
      console.error('[MessageCountRealtime] Storage error:', e);
    }
  }

  /**
   * Fetch unread message count from server
   */
  async function fetchUnreadCount() {
    if (isFetching) return lastCount;

    isFetching = true;
    try {
      const response = await fetch(CONFIG.apiEndpoint, {
        method: 'GET',
        credentials: 'same-origin',
        headers: {
          'Accept': 'application/json',
          'Cache-Control': 'no-cache'
        }
      });

      if (!response.ok) {
        console.error(`[MessageCountRealtime] API error: ${response.status}`);
        isFetching = false;
        return lastCount;
      }

      const data = await response.json().catch(() => null);
      isFetching = false;

      if (!data || data.ok !== true) {
        console.error('[MessageCountRealtime] Invalid API response:', data);
        return lastCount;
      }

      const count = parseInt(data.count) || 0;

      // Update if changed
      if (count !== lastCount) {
        lastCount = count;
        updateBadgeUI(count);
        saveCountToStorage(count);
        broadcastCountChange(count);
        console.log(`[MessageCountRealtime] Count updated: ${count}`);
      }

      return count;
    } catch (error) {
      console.error('[MessageCountRealtime] Fetch error:', error);
      isFetching = false;
      return lastCount;
    }
  }

  /**
   * Start polling for message count changes
   */
  function startPolling() {
    if (pollTimer) clearInterval(pollTimer);

    // Initial fetch
    fetchUnreadCount();

    // Poll at regular intervals
    pollTimer = setInterval(() => {
      fetchUnreadCount();
    }, CONFIG.pollInterval);

    console.log('[MessageCountRealtime] Polling started');
  }

  /**
   * Stop polling
   */
  function stopPolling() {
    if (pollTimer) {
      clearInterval(pollTimer);
      pollTimer = null;
      console.log('[MessageCountRealtime] Polling stopped');
    }
  }

  /**
   * Initialize realtime message count updater
   */
  function initialize() {
    // Hide the badge immediately unless we later learn there are unread messages.
    updateBadgeUI(lastCount);

    // Load initial count from storage if available
    try {
      const stored = localStorage.getItem(CONFIG.storageKey);
      if (stored) {
        const data = JSON.parse(stored);
        lastCount = data.count || 0;
        updateBadgeUI(lastCount);
      }
    } catch (e) {
      console.error('[MessageCountRealtime] Error loading from storage:', e);
    }

    // Start polling
    startPolling();

    // Listen for storage changes from other tabs
    window.addEventListener('storage', (event) => {
      if (event.key === CONFIG.storageKey && event.newValue) {
        try {
          const data = JSON.parse(event.newValue);
          const count = data.count || 0;
          lastCount = count;
          updateBadgeUI(count);
          console.log(`[MessageCountRealtime] Updated from storage (other tab): ${count}`);
        } catch (e) {
          console.error('[MessageCountRealtime] Error parsing storage update:', e);
        }
      }
    });

    // Listen for BroadcastChannel messages from other tabs
    if (typeof BroadcastChannel !== 'undefined') {
      try {
        const channel = new BroadcastChannel(CONFIG.broadcastChannelName);
        channel.onmessage = (event) => {
          if (event.data && event.data.type === 'message_count_update') {
            const count = event.data.count || 0;
            lastCount = count;
            updateBadgeUI(count);
            console.log(`[MessageCountRealtime] Updated from BroadcastChannel: ${count}`);
          }
        };
        window._messageCountChannel = channel;
      } catch (e) {
        console.error('[MessageCountRealtime] BroadcastChannel setup error:', e);
      }
    }

    console.log('[MessageCountRealtime] Initialized');
  }

  /**
   * Public API to manually update count (called after sending a message)
   */
  window.updateMessageCountNow = function() {
    console.log('[MessageCountRealtime] Manual update triggered');
    return fetchUnreadCount();
  };

  /**
   * Public API to force refresh
   */
  window.refreshMessageCount = function() {
    console.log('[MessageCountRealtime] Force refresh triggered');
    lastCount = -1; // Reset to force update
    return fetchUnreadCount();
  };

  // Initialize when DOM is ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initialize);
  } else {
    initialize();
  }
})();
