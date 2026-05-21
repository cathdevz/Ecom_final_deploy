// Expandable Two-Panel Chat for Seller Pages
document.addEventListener('DOMContentLoaded', function() {
  const chatTrigger = document.querySelector('.chat-trigger');
  const chatWindow = document.getElementById('chatWindow');
  const conversationList = document.getElementById('conversationList');
  const chatInput = document.getElementById('chatInput');
  const chatSend = document.getElementById('chatSend');
  const chatBody = document.getElementById('chatBody');
  const currentSellerName = document.getElementById('currentSellerName');
  const currentSellerAvatar = document.getElementById('currentSellerAvatar');
  const chatSearch = document.getElementById('chatSearch');
  const chatSidebarClose = document.getElementById('chatSidebarClose');
  const chatMenuBtn = document.getElementById('chatMenuBtn');
  const chatMenuDropdown = document.getElementById('chatMenuDropdown');
  const reportUserBtn = document.getElementById('reportUserBtn');

  // State for seller-side chat
  const threadCache = {}; // buyer_id -> messages
  const threadCacheRider = {}; // order_id -> messages
  const threadPreview = {}; // buyer_id -> order preview fallback for the whole thread
  const threadPreviewRider = {}; // order_id -> order preview fallback for the whole thread
  let currentBuyerId = null;
  let currentOrderId = null; // for rider chat
  let currentMode = 'buyer'; // 'buyer' | 'rider'
  let pollTimer = null;
  let threadsPollTimer = null;
  let timestampUpdateInterval = null;

  // Format timestamp for display
  function formatMessageTime(ts) {
    if (!ts) return '';
    try {
      // Robust timestamp parsing: if string has no timezone, treat as UTC
      function parseTs(s) {
        if (!s) return null;
        if (s instanceof Date) return s;
        if (typeof s === 'number') return new Date(s);
        const str = String(s).trim();
        // If string contains 'Z' or timezone offset like +08:00 or -0700, parse directly
        if (/[zZ]$|[+\-]\d{2}:?\d{2}$/.test(str)) return new Date(str);
        // Otherwise append 'Z' to force UTC parsing
        return new Date(str + 'Z');
      }

      const date = parseTs(ts);
      const now = new Date();
      const diffMs = now - date;
      const diffMins = Math.floor(diffMs / 60000);
      const diffHours = Math.floor(diffMs / 3600000);
      const diffDays = Math.floor(diffMs / 86400000);
      
      // Format: "HH:MM AM/PM" for time
      const hours = date.getHours();
      const minutes = date.getMinutes();
      const ampm = hours >= 12 ? 'PM' : 'AM';
      const displayHours = hours % 12 || 12;
      const displayMinutes = minutes.toString().padStart(2, '0');
      const timeStr = `${displayHours}:${displayMinutes} ${ampm}`;
      
      // Format date
      const month = date.toLocaleString('en-US', { month: 'short' });
      const day = date.getDate();
      const year = date.getFullYear();
      const dateStr = `${month} ${day}, ${year}`;
      
      // Show relative time for recent messages, full date/time for older ones
      if (diffMins < 1) {
        return `Just now • ${timeStr}`;
      } else if (diffMins < 60) {
        return `${diffMins}m ago • ${timeStr}`;
      } else if (diffHours < 24) {
        return `${diffHours}h ago • ${timeStr}`;
      } else if (diffDays < 7) {
        return `${diffDays}d ago • ${dateStr} ${timeStr}`;
      } else {
        return `${dateStr} • ${timeStr}`;
      }
    } catch (e) {
      return '';
    }
  }

  function startTimestampUpdates() {
    if (timestampUpdateInterval) clearInterval(timestampUpdateInterval);
    timestampUpdateInterval = setInterval(() => {
      if (currentMode === 'buyer' && currentBuyerId) {
        renderMessagesForBuyer(currentBuyerId);
      } else if (currentMode === 'rider' && currentOrderId) {
        renderMessagesForOrder(currentOrderId);
      }
    }, 60000); // Update every minute
  }
  
  function stopTimestampUpdates() {
    if (timestampUpdateInterval) {
      clearInterval(timestampUpdateInterval);
      timestampUpdateInterval = null;
    }
  }

  // Update the message count badge on the chat trigger button
  function updateMessageBadge() {
    const badge = document.getElementById('message-count');
    if (!badge) return;
    
    // Count unread conversations
    const unreadItems = conversationList.querySelectorAll('.conversation-item.unread');
    const unreadCount = unreadItems.length;
    
    if (unreadCount > 0) {
      badge.textContent = unreadCount;
      badge.style.display = 'flex';
    } else {
      badge.style.display = 'none';
    }
  }

  function startPolling(buyerOrOrderId) {
    if (pollTimer) clearInterval(pollTimer);
    // Auto-refresh messages every 3 seconds
    pollTimer = setInterval(() => {
      if (currentMode === 'buyer' && currentBuyerId) {
        loadThread(currentBuyerId);
      } else if (currentMode === 'rider' && currentOrderId) {
        loadRiderThread(currentOrderId);
      }
    }, 3000);
  }

  function buildOrderCardHtml(previewImageUrl, productName, orderNo) {
    if (!previewImageUrl) {
      console.warn('[buildOrderCardHtml] No image URL provided', {previewImageUrl, productName, orderNo});
      return '';
    }
    console.log('[buildOrderCardHtml] Building card with:', {previewImageUrl, productName, orderNo});
    const orderLine = orderNo ? `<div style="font-size: 11px; color: rgba(255,255,255,0.72); margin-top: 2px;">Order #${orderNo}</div>` : '';
    return `
      <div style="margin-bottom: 8px; border-radius: 10px; padding: 10px; background: rgba(0,0,0,0.45); border: 1px solid rgba(255,255,255,0.08);">
        <div style="font-size: 12px; font-weight: 700; color: rgba(255,255,255,0.95); margin-bottom: 8px;">Order Details</div>
        <div style="display:flex; gap:10px; align-items:center;">
          <img src="${previewImageUrl}" alt="Order preview" style="width: 56px; height: 56px; border-radius: 8px; object-fit: cover; display: block; background: #111;" onerror="console.error('Image failed to load:', this.src);">
          <div style="min-width:0;">
            ${productName ? `<div style="font-size: 14px; line-height: 1.25; font-weight: 600; color: #fff;">${productName}</div>` : ''}
            ${orderLine}
          </div>
        </div>
      </div>`;
  }

  function getThreadPreviewFromMessages(messages) {
    if (!Array.isArray(messages)) return null;
    return messages.find(msg => msg && (msg.order_image_url || msg.product_image_url)) || null;
  }

  async function loadRiderThread(orderId) {
    if (!orderId) return;
    console.log(`[loadRiderThread] Loading messages for order ${orderId}`);
    try {
      const res = await fetch(`/seller/rider_chat/thread?order_id=${encodeURIComponent(orderId)}`, { credentials: 'same-origin', cache: 'no-store' });
      console.log(`[loadRiderThread] Response status: ${res.status}`);
      
      if (res.ok) {
        const data = await res.json().catch((err) => {
          console.error('[loadRiderThread] JSON parse error:', err);
          return null;
        });
        
        console.log('[loadRiderThread] Response data:', data);
        console.log('[loadRiderThread] data.ok:', data?.ok);
        console.log('[loadRiderThread] data.messages:', data?.messages);
        console.log('[loadRiderThread] messages length:', data?.messages?.length);
        
        if (data && data.ok && Array.isArray(data.messages)) {
          console.log(`[loadRiderThread] Processing ${data.messages.length} messages`);
          
          threadCacheRider[orderId] = data.messages.map(m => ({
            from: m.from === 'seller' ? 'user' : 'bot',
            text: m.text,
            sender_name: m.sender_name,
            sender_role: m.from,
            ts: m.ts || null,
            product_image_url: m.product_image_url || null,
            order_image_url: m.order_image_url || null,
            product_name: m.product_name || null,
            order_no: m.order_no || null
          }));
          
          console.log('[loadRiderThread] Cached messages:', threadCacheRider[orderId]);
          
          threadPreviewRider[orderId] = getThreadPreviewFromMessages(threadCacheRider[orderId]);
          renderMessagesForOrder(orderId);
        } else {
          console.warn('[loadRiderThread] Invalid response format or no messages');
          console.warn('[loadRiderThread] data.ok:', data?.ok);
          console.warn('[loadRiderThread] is array:', Array.isArray(data?.messages));
        }
      } else {
        console.error(`[loadRiderThread] HTTP error: ${res.status}`);
      }
    } catch (err) {
      console.error('[loadRiderThread] Error:', err);
    }
  }

  function stopPolling() {
    if (pollTimer) {
      clearInterval(pollTimer);
      pollTimer = null;
    }
  }

  async function loadThread(buyerId) {
    if (!buyerId) return;
    try {
      const res = await fetch(`/seller/chat/thread?buyer_id=${encodeURIComponent(buyerId)}`, { credentials: 'same-origin', cache: 'no-store' });
      if (res.ok) {
        const data = await res.json().catch(() => null);
        if (data && data.ok && Array.isArray(data.messages)) {
          threadCache[buyerId] = data.messages.map(m => ({ 
            from: m.from === 'seller' ? 'user' : 'bot', 
            text: m.text,
            sender_name: m.sender_name,
            sender_role: m.from,
            ts: m.ts || null,
            product_image_url: m.product_image_url || null,
            order_image_url: m.order_image_url || null,
            product_name: m.product_name || null,
            order_no: m.order_no || null
          }));
          threadPreview[buyerId] = getThreadPreviewFromMessages(threadCache[buyerId]);
          renderMessagesForBuyer(buyerId);
        }
      }
    } catch {}
  }

  function renderMessagesForBuyer(buyerId) {
    const messages = threadCache[buyerId] || [];
    const fallbackPreview = threadPreview[buyerId] || null;
    chatBody.innerHTML = '';
    messages.forEach(msg => {
      const who = msg.from || 'bot';
      const txt = msg.text || '';
      const senderName = msg.sender_name || (who === 'user' ? 'Seller' : 'Buyer');
      const senderLabel = who === 'user' ? 'SELLER' : 'BUYER';
      const timestamp = msg.ts || (msg.created_at ? new Date(msg.created_at).toISOString() : new Date().toISOString());
      const timeDisplay = formatMessageTime(timestamp);

      const msgEl = document.createElement('div');
      msgEl.className = `chat-message ${who}`;
      
      // Check if message contains product/order reference with image
      let contentHtml = `<p>${txt}</p>`;
      
      // If message contains image data (from server), display it
      const previewImageUrl = msg.order_image_url || msg.product_image_url || (fallbackPreview && (fallbackPreview.order_image_url || fallbackPreview.product_image_url)) || '';
      const previewProductName = msg.product_name || (fallbackPreview && fallbackPreview.product_name) || '';
      const previewOrderNo = msg.order_no || (fallbackPreview && fallbackPreview.order_no) || '';
      console.log('[renderMessagesForBuyer] Message preview:', {previewImageUrl, previewProductName, previewOrderNo, msg});
      if (previewImageUrl) {
        contentHtml = `${buildOrderCardHtml(previewImageUrl, previewProductName, previewOrderNo)}<p>${txt}</p>`;
      }
      
      msgEl.innerHTML = `
        <div class="message-content">
          <div class="message-header" style="font-size: 0.75rem; font-weight: 600; margin-bottom: 4px; color: #666;">
            [${senderLabel}] ${senderName}
          </div>
          ${contentHtml}
          ${timeDisplay ? `<div class="message-time" style="font-size: 0.5rem; color: rgba(128, 128, 128, 0.7); margin-top: 3px; letter-spacing: 0.2px;">${timeDisplay}</div>` : ''}
        </div>`;
      chatBody.appendChild(msgEl);
    });
    chatBody.scrollTop = chatBody.scrollHeight;
  }

  function renderMessagesForOrder(orderId) {
    console.log(`\n${'='.repeat(80)}`);
    console.log(`[renderMessagesForOrder] ===== START =====`);
    console.log(`${'='.repeat(80)}`);
    console.log(`[renderMessagesForOrder] Order ID: ${orderId}`);
    
    const messages = threadCacheRider[orderId] || [];
    const fallbackPreview = threadPreviewRider[orderId] || null;
    
    console.log(`[renderMessagesForOrder] Messages in cache: ${messages.length}`);
    console.log(`[renderMessagesForOrder] Fallback preview:`, fallbackPreview);
    
    if (messages.length === 0) {
      console.warn(`[renderMessagesForOrder] ⚠️  No messages to render!`);
      console.warn(`[renderMessagesForOrder] This means:`);
      console.warn(`  1. API returned empty messages array`);
      console.warn(`  2. Messages were not cached properly`);
      console.warn(`  3. Wrong order_id`);
    }
    
    chatBody.innerHTML = '';
    console.log(`[renderMessagesForOrder] Cleared chat body`);
    
    messages.forEach((msg, idx) => {
      const who = msg.from || 'bot';
      const txt = msg.text || '';
      const senderName = msg.sender_name || (who === 'user' ? 'Seller' : 'Rider');
      const senderLabel = who === 'user' ? 'SELLER' : 'RIDER';
      const timestamp = msg.ts || (msg.created_at ? new Date(msg.created_at).toISOString() : new Date().toISOString());
      const timeDisplay = formatMessageTime(timestamp);

      console.log(`[renderMessagesForOrder] Rendering message ${idx + 1}/${messages.length}:`);
      console.log(`  - from: ${who}`);
      console.log(`  - sender_name: ${senderName}`);
      console.log(`  - text: ${txt.substring(0, 50)}${txt.length > 50 ? '...' : ''}`);
      console.log(`  - timestamp: ${timestamp}`);

      const msgEl = document.createElement('div');
      msgEl.className = `chat-message ${who}`;
      
      // Check if message contains product/order reference with image
      let contentHtml = `<p>${txt}</p>`;
      
      // If message contains image data (from server), display it
      const previewImageUrl = msg.order_image_url || msg.product_image_url || (fallbackPreview && (fallbackPreview.order_image_url || fallbackPreview.product_image_url)) || '';
      const previewProductName = msg.product_name || (fallbackPreview && fallbackPreview.product_name) || '';
      const previewOrderNo = msg.order_no || (fallbackPreview && fallbackPreview.order_no) || '';
      
      console.log(`[renderMessagesForOrder] Message ${idx + 1} preview data:`, {
        previewImageUrl,
        previewProductName,
        previewOrderNo
      });
      
      if (previewImageUrl) {
        console.log(`[renderMessagesForOrder] Message ${idx + 1} has image, building order card`);
        contentHtml = `${buildOrderCardHtml(previewImageUrl, previewProductName, previewOrderNo)}<p>${txt}</p>`;
      }
      
      msgEl.innerHTML = `
        <div class="message-content">
          <div class="message-header" style="font-size: 0.75rem; font-weight: 600; margin-bottom: 4px; color: #666;">
            [${senderLabel}] ${senderName}
          </div>
          ${contentHtml}
          ${timeDisplay ? `<div class="message-time" style="font-size: 0.5rem; color: rgba(128, 128, 128, 0.7); margin-top: 3px; letter-spacing: 0.2px;">${timeDisplay}</div>` : ''}
        </div>`;
      
      chatBody.appendChild(msgEl);
      console.log(`[renderMessagesForOrder] ✅ Message ${idx + 1} rendered`);
    });
    
    chatBody.scrollTop = chatBody.scrollHeight;
    console.log(`[renderMessagesForOrder] Scrolled to bottom`);
    
    console.log(`\n[renderMessagesForOrder] ===== SUMMARY =====`);
    console.log(`  - Total messages rendered: ${messages.length}`);
    console.log(`  - Chat body children: ${chatBody.children.length}`);
    console.log(`${'='.repeat(80)}`);
    console.log(`[renderMessagesForOrder] ===== END =====`);
    console.log(`${'='.repeat(80)}\n`);
  }

  async function fetchSellerThreads() {
    try {
      const res = await fetch('/seller/chat/threads', { credentials: 'same-origin', cache: 'no-store' });
      if (!res.ok) return;
      const data = await res.json().catch(() => null);
      if (!data || !data.ok || !Array.isArray(data.items)) return;
      // Build conversation list from buyers (check for duplicates, don't clear list)
      data.items.forEach(item => {
        const buyerId = String(item.buyer_id);
        const isUnread = item.is_unread === 1;
        // Skip if already exists
        if (conversationList.querySelector(`[data-buyer-id='${buyerId}']`)) {
          // Update snippet and unread status if exists
          const existingItem = conversationList.querySelector(`[data-buyer-id='${buyerId}']`);
          existingItem.style.position = 'relative';
          const snippet = item.last_text || '';
          const snippetEl = existingItem.querySelector('.convo-snippet');
          if (snippetEl) snippetEl.textContent = snippet.length > 32 ? snippet.slice(0,31)+'…' : snippet;
          
          // Update unread status
          if (isUnread) {
            existingItem.classList.add('unread');
            existingItem.dataset.unread = 'true';
            let badge = existingItem.querySelector('.convo-unread-badge');
            if (!badge) {
              badge = document.createElement('div');
              badge.className = 'convo-unread-badge';
              existingItem.appendChild(badge);
            }
            // Style snippet as bold and white
            const snippetEl = existingItem.querySelector('.convo-snippet');
            if (snippetEl) {
              snippetEl.style.color = '#ffffff';
              snippetEl.style.fontWeight = '600';
            }
          } else {
            existingItem.classList.remove('unread');
            existingItem.dataset.unread = 'false';
            const badge = existingItem.querySelector('.convo-unread-badge');
            if (badge) badge.remove();
            // Reset snippet styling
            const snippetEl = existingItem.querySelector('.convo-snippet');
            if (snippetEl) {
              snippetEl.style.color = '';
              snippetEl.style.fontWeight = '';
            }
          }
          return;
        }
        const buyerName = item.buyer_name || 'Buyer';
        const snippet = item.last_text || '';
        const avatarUrl = item.buyer_avatar_url || '';
        const el = document.createElement('div');
        el.className = 'conversation-item' + (isUnread ? ' unread' : '');
        el.setAttribute('data-buyer-id', buyerId);
        el.setAttribute('data-buyer-name', buyerName);
        el.dataset.unread = isUnread ? 'true' : 'false';
        el.style.position = 'relative';
        const initial = (buyerName || 'B').substring(0,1).toUpperCase();
        
        // Create avatar element - use image if available, otherwise use initial
        let avatarHtml;
        if (avatarUrl) {
          avatarHtml = `<img src="${avatarUrl}" alt="${buyerName}" class="convo-avatar" style="object-fit: cover;">`;
        } else {
          avatarHtml = `<div class="convo-avatar">${initial}</div>`;
        }
        
        const badgeHtml = isUnread ? '<div class="convo-unread-badge"></div>' : '';
        const snippetStyle = isUnread ? 'style="color: #ffffff; font-weight: 600;"' : '';
        
        el.innerHTML = `
          ${avatarHtml}
          <div class="convo-details">
            <h4 class="convo-title">${buyerName}</h4>
            <p class="convo-snippet" ${snippetStyle}>${snippet.length > 32 ? snippet.slice(0,31)+'…' : snippet}</p>
          </div>
          <span style="font-size:7px;font-weight:600;color:#ffffff;background:rgba(16,185,129,0.15);border:1px solid #10b981;padding:1px 4px;border-radius:6px;margin-left:auto;margin-right:8px;flex-shrink:0;letter-spacing:0.5px;">BUYER</span>
          ${badgeHtml}
        `;
        conversationList.appendChild(el);
      });
      // Update message count badge
      updateMessageBadge();
    } catch {}
  }

  async function fetchSellerRiderThreads() {
    try {
      const res = await fetch('/seller/rider_chat/threads', { credentials: 'same-origin', cache: 'no-store' });
      if (!res.ok) return;
      const data = await res.json().catch(() => null);
      if (!data || !data.ok || !Array.isArray(data.items)) return;
      if (!conversationList) return;
      // Rebuild rider entries to avoid duplicates across multiple orders for same rider
      const existingRiderItems = conversationList.querySelectorAll(".conversation-item[data-rider-name]");
      existingRiderItems.forEach(el => el.remove());

      // Group by rider_id, choose the latest message/order per rider
      const byRider = new Map();
      data.items.forEach(row => {
        const riderId = String(row.rider_id || '');
        if (!riderId) return;
        const ts = row.last_at ? Date.parse(row.last_at) || 0 : 0;
        const prev = byRider.get(riderId);
        if (!prev || ts > prev.ts) {
          byRider.set(riderId, {
            rider_id: riderId,
            rider_name: row.rider_name || 'Rider',
            order_id: String(row.order_id || ''),
            snippet: row.last_text || '',
            is_unread: row.is_unread === 1,
            ts
          });
        }
      });

      byRider.forEach(item => {
        const isUnread = item.is_unread;
        const el = document.createElement('div');
        el.className = 'conversation-item' + (isUnread ? ' unread' : '');
        el.setAttribute('data-rider-id', item.rider_id);
        el.setAttribute('data-order-id', item.order_id);
        el.setAttribute('data-rider-name', item.rider_name);
        el.dataset.unread = isUnread ? 'true' : 'false';
        el.style.position = 'relative';
        const initial = (item.rider_name || 'R').substring(0,1).toUpperCase();
        const snip = item.snippet;
        const badgeHtml = isUnread ? '<div class="convo-unread-badge"></div>' : '';
        const snippetStyle = isUnread ? 'style="color: #ffffff; font-weight: 600;"' : '';
        // For riders, we don't have avatar info in the current API, so use initial
        el.innerHTML = `
          <div class="convo-avatar">${initial}</div>
          <div class="convo-details">
            <h4 class="convo-title">${item.rider_name}</h4>
            <p class="convo-snippet" ${snippetStyle}>${snip.length > 32 ? snip.slice(0,31)+'…' : snip}</p>
          </div>
          <span style="font-size:8px;font-weight:600;color:#ffffff;background:rgba(59,130,246,0.15);border:1px solid #3b82f6;padding:2px 6px;border-radius:6px;margin-left:auto;margin-right:8px;flex-shrink:0;letter-spacing:0.5px;">RIDER</span>
          ${badgeHtml}
        `;
        conversationList.appendChild(el);
      });
      // Update message count badge
      updateMessageBadge();
    } catch {}
  }

  async function openConversationByBuyer(buyerId, buyerName) {
    if (!buyerId) return;
    
    currentMode = 'buyer';
    currentOrderId = null;
    currentBuyerId = String(buyerId);
    
    // Try to find existing item in list
    let item = conversationList.querySelector(`[data-buyer-id='${buyerId}']`);
    
    // If not found, create item (use provided name or fetch from backend)
    if (!item) {
      let resolvedBuyerName = buyerName || 'Buyer';
      
      // If no name provided, try to fetch from backend
      if (!buyerName) {
        try {
          const res = await fetch(`/seller/chat/thread?buyer_id=${encodeURIComponent(buyerId)}`, { credentials: 'same-origin', cache: 'no-store' });
          if (res.ok) {
            const data = await res.json().catch(() => null);
            if (data && data.ok && data.messages && data.messages.length > 0) {
              const buyerMsg = data.messages.find(m => m.from === 'buyer');
              if (buyerMsg && buyerMsg.sender_name) resolvedBuyerName = buyerMsg.sender_name;
            }
          }
        } catch {}
      }
      
      // Create conversation item
      const el = document.createElement('div');
      el.className = 'conversation-item';
      el.setAttribute('data-buyer-id', buyerId);
      el.setAttribute('data-buyer-name', resolvedBuyerName);
      const initial = (resolvedBuyerName || 'B').substring(0,1).toUpperCase();
      
      // For new conversations, we don't have avatar info yet, so use initial
      el.innerHTML = `
        <div class="convo-avatar">${initial}</div>
        <div class="convo-details">
          <h4 class="convo-title">${resolvedBuyerName}</h4>
          <p class="convo-snippet"></p>
        </div>
        <span style="font-size:7px;font-weight:600;color:#ffffff;background:rgba(16,185,129,0.15);border:1px solid #10b981;padding:1px 4px;border-radius:6px;margin-left:auto;margin-right:8px;flex-shrink:0;letter-spacing:0.5px;">BUYER</span>
      `;
      conversationList.insertBefore(el, conversationList.firstChild);
      item = el;
    }
    
    // Activate item if found or created
    if (item) {
      const active = conversationList.querySelector('.active');
      if (active) active.classList.remove('active');
      item.classList.add('active');
      const buyerName = item.getAttribute('data-buyer-name') || 'Buyer';
      const initial = (buyerName || 'B').substring(0,1).toUpperCase();
      if (currentSellerName) currentSellerName.innerHTML = buyerName;
      
      // Mark as read in UI
      item.classList.remove('unread');
      item.dataset.unread = 'false';
      const badge = item.querySelector('.convo-unread-badge');
      if (badge) badge.remove();
      // Reset snippet styling
      const snippetEl = item.querySelector('.convo-snippet');
      if (snippetEl) {
        snippetEl.style.color = '';
        snippetEl.style.fontWeight = '';
      }
      
      // Check if item has an avatar image
      const avatarImg = item.querySelector('.convo-avatar[src]'); // img tag with src attribute
      if (currentSellerAvatar) {
        if (avatarImg) {
          // Replace text with image
          currentSellerAvatar.innerHTML = `<img src="${avatarImg.src}" alt="${buyerName}" class="convo-avatar" style="object-fit: cover;">`;
        } else {
          currentSellerAvatar.textContent = initial;
        }
      }
    } else {
      // Fallback if still not found
      if (currentSellerName) currentSellerName.innerHTML = 'Buyer';
      if (currentSellerAvatar) currentSellerAvatar.textContent = 'B';
    }

    // Mark as read in database
    (async () => {
      try {
        await fetch(`/seller/chat/mark_read?buyer_id=${currentBuyerId}`, { 
          method: 'POST',
          credentials: 'same-origin'
        });
      } catch (e) {
        console.error('Error marking as read:', e);
      }
    })();

    await loadThread(currentBuyerId);
    startPolling(currentBuyerId);  // Start auto-refresh every 3 seconds
    startTimestampUpdates();
    if (chatWindow) chatWindow.classList.add('expanded');
    if (chatInput) chatInput.focus();
  }

  async function openConversationByOrder(orderId) {
    if (!orderId) return;
    
    currentMode = 'rider';
    currentBuyerId = null;
    currentOrderId = String(orderId);

    let riderId = null;
    let riderName = 'Rider';
    // Fetch thread to resolve rider identity (prevents duplicates across orders)
    try {
      const res = await fetch(`/seller/rider_chat/thread?order_id=${encodeURIComponent(orderId)}`, { credentials: 'same-origin', cache: 'no-store' });
      if (res.ok) {
        const data = await res.json().catch(() => null);
        if (data && data.ok) {
          riderId = data.rider && data.rider.id ? String(data.rider.id) : null;
          if (data.rider && data.rider.name) riderName = data.rider.name;
        }
      }
    } catch {}
    
    // Prefer locating by rider-id to avoid duplicates
    let item = riderId ? conversationList.querySelector(`[data-rider-id='${riderId}']`) : null;
    if (!item) {
      // Fallback: order-based lookup
      item = conversationList.querySelector(`[data-order-id='${orderId}']`);
    }

    if (!item) {
      // Create conversation item (per rider)
      const el = document.createElement('div');
      el.className = 'conversation-item';
      if (riderId) el.setAttribute('data-rider-id', riderId);
      el.setAttribute('data-order-id', String(orderId));
      el.setAttribute('data-rider-name', riderName);
      const initial = (riderName || 'R').substring(0,1).toUpperCase();
      el.innerHTML = `
        <div class="convo-avatar">${initial}</div>
        <div class="convo-details">
          <h4 class="convo-title">${riderName}</h4>
          <p class="convo-snippet"></p>
        </div>
        <span style="font-size:7px;font-weight:600;color:#ffffff;background:rgba(59,130,246,0.15);border:1px solid #3b82f6;padding:1px 4px;border-radius:6px;margin-left:auto;margin-right:8px;flex-shrink:0;letter-spacing:0.5px;">RIDER</span>
      `;
      conversationList.insertBefore(el, conversationList.firstChild);
      item = el;
    } else {
      // Update context/order for existing rider entry
      item.setAttribute('data-order-id', String(orderId));
      if (riderId) item.setAttribute('data-rider-id', riderId);
      if (riderName) item.setAttribute('data-rider-name', riderName);
      const titleEl = item.querySelector('.convo-title');
      const avatarEl = item.querySelector('.convo-avatar');
      const initial = (riderName || 'R').substring(0,1).toUpperCase();
      if (titleEl) titleEl.innerHTML = `${riderName}`;
      if (avatarEl) avatarEl.textContent = initial;
    }
    
    // Activate item
    if (item) {
      const active = conversationList.querySelector('.active');
      if (active) active.classList.remove('active');
      item.classList.add('active');
      const initial = (riderName || 'R').substring(0,1).toUpperCase();
      if (currentSellerName) currentSellerName.innerHTML = riderName;
      if (currentSellerAvatar) currentSellerAvatar.textContent = initial;
      
      // Mark as read in UI
      item.classList.remove('unread');
      item.dataset.unread = 'false';
      const badge = item.querySelector('.convo-unread-badge');
      if (badge) badge.remove();
      // Reset snippet styling
      const snippetEl = item.querySelector('.convo-snippet');
      if (snippetEl) {
        snippetEl.style.color = '';
        snippetEl.style.fontWeight = '';
      }
    } else {
      if (currentSellerName) currentSellerName.innerHTML = 'Rider';
      if (currentSellerAvatar) currentSellerAvatar.textContent = 'R';
    }

    // Mark as read in database
    (async () => {
      try {
        await fetch(`/seller/rider_chat/mark_read?order_id=${currentOrderId}`, { 
          method: 'POST',
          credentials: 'same-origin'
        });
      } catch (e) {
        console.error('Error marking as read:', e);
      }
    })();

    await loadRiderThread(currentOrderId);
    startPolling(currentOrderId);
    startTimestampUpdates();
    if (chatWindow) chatWindow.classList.add('expanded');
    if (chatInput) chatInput.focus();
  }

  // Menu toggle functionality
  if (chatMenuBtn && chatMenuDropdown) {
    chatMenuBtn.addEventListener('click', (e) => {
      e.preventDefault();
      e.stopPropagation();
      chatMenuDropdown.classList.toggle('active');
    });
  }

  // Close menu when clicking outside
  document.addEventListener('click', (e) => {
    if (chatMenuDropdown && chatMenuBtn) {
      if (!chatMenuBtn.contains(e.target) && !chatMenuDropdown.contains(e.target)) {
        chatMenuDropdown.classList.remove('active');
      }
    }
  });

  // Report user functionality
  if (reportUserBtn) {
    reportUserBtn.addEventListener('click', async (e) => {
      e.preventDefault();
      e.stopPropagation();
      
      // Close the menu
      if (chatMenuDropdown) chatMenuDropdown.classList.remove('active');
      
      // Get the current user being chatted with
      let reportedUserId = null;
      let reportedUserName = null;
      let reportedUserType = null;
      
      if (currentMode === 'buyer' && currentBuyerId) {
        reportedUserId = currentBuyerId;
        reportedUserName = currentSellerName ? currentSellerName.textContent.split('<')[0].trim() : 'Buyer';
        reportedUserType = 'buyer';
      } else if (currentMode === 'rider' && currentOrderId) {
        // For rider reports, we need the rider_id, not order_id
        const item = conversationList.querySelector(`[data-order-id='${currentOrderId}'][data-rider-id]`);
        if (item) {
          const riderId = item.getAttribute('data-rider-id');
          if (riderId) {
            reportedUserId = riderId;
            reportedUserName = item.getAttribute('data-rider-name') || 'Rider';
            reportedUserType = 'rider';
          }
        }
      }
      
      if (!reportedUserId) {
        console.log('No reported user ID found');
        // Show error in the modal if it exists, otherwise fallback to alert
        const errorMsg = document.getElementById('reportError');
        if (errorMsg) {
          errorMsg.textContent = 'Please select a conversation first';
          errorMsg.style.display = 'block';
        } else {
          alert('Please select a conversation first');
        }
        return;
      }
      
      console.log('Report user ID:', reportedUserId, 'Type:', reportedUserType);
      
      // Open the report modal with user details
      const modal = document.getElementById('reportModal');
      console.log('Modal found:', !!modal);
      if (!modal) {
        console.error('Report modal not found in DOM');
        alert('Report modal not found. Please refresh the page.');
        return;
      }
      
      const violationTypeSelect = document.getElementById('violationType');
      console.log('Violation type select found:', !!violationTypeSelect);
      
      document.getElementById('reportedUserId').value = reportedUserId;
      document.getElementById('reportedUserType').value = reportedUserType;
      document.getElementById('description').value = '';
      
      // Clear existing options except the first one
      while (violationTypeSelect.options.length > 1) {
        violationTypeSelect.remove(1);
      }
      
      // Add violation types based on user type
      const buyerViolations = [
        'Buyer refuses to receive the order',
        'Buyer places fake or multiple unclaimed COD orders',
        'Buyer files false damage or wrong-item claims',
        'Buyer returns used or worn items',
        'Buyer switches items during return',
        'Buyer harasses or threatens the seller',
        'Buyer abuses refund or return policies',
        'Buyer demands unfair discounts',
        'Buyer provides an incorrect or fake address',
        'Buyer is unresponsive during delivery or return process'
      ];
      
      const riderViolations = [
        'Rider delays pickup without valid reason',
        'Rider mishandles or damages the parcel',
        'Rider picks up the wrong item',
        'Rider is rude or disrespectful to the seller',
        'Rider loses the parcel during delivery',
        'Rider refuses to pick up the order',
        'Rider does not follow pickup instructions',
        'Rider falsely reports that the item is unavailable',
        'Rider attempts to open or tamper with the package',
        'Rider overcharges or asks for extra fees'
      ];
      
      const sellerViolations = [
        'Seller sends wrong or defective items',
        'Seller sends counterfeit or fake products',
        'Seller misrepresents product quality or condition',
        'Seller does not ship the order on time',
        'Seller refuses to accept returns or refunds',
        'Seller is rude or disrespectful to the buyer',
        'Seller overcharges or adds hidden fees',
        'Seller sends incomplete orders',
        'Seller provides incorrect product information',
        'Seller harasses or threatens the buyer'
      ];
      
      // Add the appropriate violations based on user type
      let violations;
      if (reportedUserType === 'buyer') {
        violations = buyerViolations;
      } else if (reportedUserType === 'rider') {
        violations = riderViolations;
      } else if (reportedUserType === 'seller') {
        violations = sellerViolations;
      } else {
        violations = [];
      }
      violations.forEach(violation => {
        const option = new Option(violation, violation);
        violationTypeSelect.add(option);
      });
      
      const errorMsg = document.getElementById('reportError');
      if (errorMsg) errorMsg.style.display = 'none';
      
      // Show the modal using class (CSS has !important rule)
      console.log('Showing modal...');
      modal.classList.add('active');
      modal.style.display = 'flex';
      modal.style.visibility = 'visible';
      modal.style.opacity = '1';
      document.body.style.overflow = 'hidden';
      modal.focus(); // Focus the modal for keyboard navigation
      console.log('Modal displayed. Current display:', modal.style.display);
      
      // Close modal when clicking outside
      const closeModal = () => {
        modal.classList.remove('active');
        modal.style.display = 'none';
        document.body.style.overflow = 'auto';
      };
      
      // Close when clicking the close button
      const closeButton = modal.querySelector('.close-modal');
      if (closeButton) {
        closeButton.onclick = closeModal;
      }
      
      // Close when clicking outside the modal content
      modal.onclick = (e) => {
        if (e.target === modal) {
          closeModal();
        }
      };
      
      // Close with Escape key
      document.onkeydown = (e) => {
        if (e.key === 'Escape' && (modal.classList.contains('active') || modal.style.display === 'flex')) {
          closeModal();
        }
      };
      
      // Toast helper for success notification - using same design as thank you popup
      function showSuccessToast() {
        const existing = document.querySelector('.notification-popup');
        if (existing) existing.remove();
        const existingBackdrop = document.querySelector('.notification-popup-backdrop');
        if (existingBackdrop) existingBackdrop.remove();
        
        const backdrop = document.createElement('div');
        backdrop.className = 'notification-popup-backdrop';
        document.body.appendChild(backdrop);
        
        const popup = document.createElement('div');
        popup.className = 'notification-popup success';
        popup.innerHTML = `
          <span class="notification-popup-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
              <polyline points="20 6 9 17 4 12"></polyline>
            </svg>
          </span>
          <div class="notification-popup-message">Report Successful</div>
        `;
        document.body.appendChild(popup);
        
        setTimeout(() => {
          popup.classList.add('show');
          backdrop.classList.add('show');
        }, 10);
        
        setTimeout(() => {
          popup.classList.remove('show');
          backdrop.classList.remove('show');
          setTimeout(() => {
            popup.remove();
            backdrop.remove();
          }, 300);
        }, 2000);
      }

      // Add form submission handler if not already added
      const reportForm = document.getElementById('reportForm');
      if (reportForm && !reportForm.dataset.handlerAdded) {
        reportForm.addEventListener('submit', async (e) => {
          e.preventDefault();
          
          const userId = document.getElementById('reportedUserId').value;
          const userType = document.getElementById('reportedUserType').value;
          const violationType = document.getElementById('violationType').value;
          const description = document.getElementById('description').value.trim();
          
          const errorMsg = document.getElementById('reportError');
          
          // Validate form
          if (!violationType) {
            if (errorMsg) {
              errorMsg.textContent = 'Please select a violation type';
              errorMsg.style.display = 'block';
            }
            return;
          }
          
          if (!description) {
            if (errorMsg) {
              errorMsg.textContent = 'Please provide a description';
              errorMsg.style.display = 'block';
            }
            return;
          }
          
          try {
            // Send report to server (JSON API)
            const response = await fetch('/api/report-user', {
              method: 'POST',
              credentials: 'same-origin',
              headers: {
                'Content-Type': 'application/json',
                'Accept': 'application/json',
              },
              body: JSON.stringify({
                reported_user_id: Number(userId),
                reason: `${violationType || 'Report'}: ${description}`.trim(),
                context: userType ? `type:${userType}` : '',
              })
            });
            
            // Safely parse JSON only if server responded with JSON
            const ct = (response.headers.get('content-type') || '').toLowerCase();
            let data = {};
            if (ct.includes('application/json')) {
              data = await response.json().catch(() => ({}));
            } else {
              const text = await response.text().catch(() => '');
              throw new Error(text || `Unexpected response (HTTP ${response.status})`);
            }
            if (!response.ok || !data || data.success !== true) {
              throw new Error((data && data.message) || `Failed to submit report (HTTP ${response.status})`);
            }
            
            // Close modal and show toast notification
            const form = e.target;
            form.reset();
            modal.classList.remove('active');
            modal.style.display = 'none';
            document.body.style.overflow = 'auto';
            showSuccessToast();
            
          } catch (error) {
            console.error('Error submitting report:', error);
            if (errorMsg) {
              errorMsg.textContent = (error && error.message) ? error.message : 'Error submitting report. Please try again.';
              errorMsg.style.display = 'block';
            }
          }
        });
        
        // Mark form as having handler to prevent duplicate handlers
        reportForm.dataset.handlerAdded = 'true';
      }
    });
  }

  if (chatTrigger && chatWindow) {
    chatTrigger.addEventListener('click', async () => {
      const willOpen = !chatWindow.classList.contains('active');
      chatWindow.classList.toggle('active');
      // On open, always refresh both buyer and rider threads
      await fetchSellerThreads();
      await fetchSellerRiderThreads();
      // Auto-refresh thread lists while window is open
      if (willOpen) {
        if (threadsPollTimer) clearInterval(threadsPollTimer);
        threadsPollTimer = setInterval(() => { fetchSellerThreads(); fetchSellerRiderThreads(); }, 5000);
        showChatBackdrop();
      } else {
        if (threadsPollTimer) { clearInterval(threadsPollTimer); threadsPollTimer = null; }
        hideChatBackdrop();
      }
    });
    // Create and manage backdrop for chat window
    function ensureChatBackdrop() {
      let backdrop = document.getElementById('chatWindowBackdrop');
      if (!backdrop) {
        backdrop = document.createElement('div');
        backdrop.id = 'chatWindowBackdrop';
        backdrop.style.cssText = `
          position: fixed;
          inset: 0;
          background: rgba(0, 0, 0, 0.3);
          backdrop-filter: blur(2px);
          z-index: 9998;
          opacity: 0;
          pointer-events: none;
          transition: opacity 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        `;
        document.body.appendChild(backdrop);
        
        // Close chat window when clicking on backdrop
      backdrop.addEventListener('click', (e) => {
        e.stopPropagation();
        closeChatWindowUI();
      });
      }
      return backdrop;
    }

    // Show backdrop when chat window opens
    function showChatBackdrop() {
      const backdrop = ensureChatBackdrop();
      setTimeout(() => {
        backdrop.style.opacity = '1';
        backdrop.style.pointerEvents = 'auto';
      }, 10);
    }

    // Hide backdrop when chat window closes
    function hideChatBackdrop() {
      const backdrop = document.getElementById('chatWindowBackdrop');
      if (backdrop) {
        backdrop.style.opacity = '0';
        backdrop.style.pointerEvents = 'none';
        setTimeout(() => {
          if (backdrop && backdrop.style.opacity === '0') {
            backdrop.remove();
          }
        }, 300);
      }
    }

    function closeChatWindowUI() {
      chatWindow.classList.remove('active');
      chatWindow.classList.remove('expanded');
      stopPolling();
      stopTimestampUpdates();
      if (threadsPollTimer) { clearInterval(threadsPollTimer); threadsPollTimer = null; }
      if (chatMenuDropdown) chatMenuDropdown.classList.remove('active');
      hideChatBackdrop();
    }

    // Monitor chat window active state and ensure backdrop is shown
    if (chatWindow) {
      // Use MutationObserver to watch for class changes
      const observer = new MutationObserver((mutations) => {
        mutations.forEach((mutation) => {
          if (mutation.type === 'attributes' && mutation.attributeName === 'class') {
            const isActive = chatWindow.classList.contains('active');
            if (isActive) {
              // Ensure backdrop is shown when window becomes active
              showChatBackdrop();
            } else {
              // Hide backdrop when window becomes inactive
              hideChatBackdrop();
            }
          }
        });
      });
      observer.observe(chatWindow, { attributes: true, attributeFilter: ['class'] });
      
      // Add document-level click handler to close chat window when clicking outside
      document.addEventListener('click', (e) => {
        if (!chatWindow.classList.contains('active')) return;
        
        // Check if click is outside chat window
        const clickedInsideChat = chatWindow.contains(e.target);
        const clickedOnTrigger = e.target.closest('.chat-trigger');
        
        // Close if clicking outside chat window (but not on trigger button)
        if (!clickedInsideChat && !clickedOnTrigger) {
          closeChatWindowUI();
        }
      });
    }

    if (chatSidebarClose) {
      chatSidebarClose.addEventListener('click', (e) => {
        e.preventDefault();
        e.stopPropagation();
        closeChatWindowUI();
      });
    }

    if (conversationList) {
      conversationList.addEventListener('click', (e) => {
        const item = e.target.closest('.conversation-item');
        if (!item) return;
        const buyerId = item.getAttribute('data-buyer-id');
        const orderId = item.getAttribute('data-order-id');
        if (buyerId) {
          openConversationByBuyer(buyerId);
          return;
        }
        if (orderId) {
          openConversationByOrder(orderId);
        }
      });
    }

    async function sendMessage() {
      const text = (chatInput && chatInput.value || '').trim();
      if (!text) return;
      if (currentMode === 'buyer' && !currentBuyerId) return;
      if (currentMode === 'rider' && !currentOrderId) return;
      chatInput.value = '';
      // Optimistic append as seller ('user' side)
      const currentTime = new Date().toISOString();
      if (currentMode === 'buyer') {
        if (!threadCache[currentBuyerId]) threadCache[currentBuyerId] = [];
        threadCache[currentBuyerId].push({ from: 'user', text, ts: currentTime });
        renderMessagesForBuyer(currentBuyerId);
      } else {
        if (!threadCacheRider[currentOrderId]) threadCacheRider[currentOrderId] = [];
        threadCacheRider[currentOrderId].push({ from: 'user', text, ts: currentTime });
        renderMessagesForOrder(currentOrderId);
      }
      // Update snippet
      try {
        const sel = currentMode === 'buyer' ? `[data-buyer-id='${currentBuyerId}']` : `[data-order-id='${currentOrderId}']`;
        const item = conversationList && conversationList.querySelector(sel);
        if (item) {
          const snippet = item.querySelector('.convo-snippet');
          if (snippet) snippet.textContent = text.length > 32 ? text.slice(0,31)+'…' : text;
        }
      } catch {}
      try {
        if (currentMode === 'buyer') {
          const form = new URLSearchParams();
          form.set('buyer_id', String(currentBuyerId));
          form.set('text', text);
          const res = await fetch('/seller/chat/send', {
            method: 'POST',
            headers: { 'Accept': 'application/json', 'Content-Type': 'application/x-www-form-urlencoded' },
            credentials: 'same-origin',
            cache: 'no-store',
            body: form.toString()
          });
          const data = await res.json().catch(() => ({}));
          if (!res.ok || data.ok === false) {
            alert((data && data.error) ? `Failed to send: ${data.error}` : 'Failed to send message.');
          } else {
            // Refresh thread to reflect server state
            await loadThread(currentBuyerId);
            // Trigger realtime message count update
            if (typeof window.updateMessageCountNow === 'function') {
              setTimeout(() => {
                window.updateMessageCountNow();
              }, 500);
            }
          }
        } else {
          const form = new URLSearchParams();
          form.set('order_id', String(currentOrderId));
          form.set('text', text);
          const res = await fetch('/seller/rider_chat/send', {
            method: 'POST',
            headers: { 'Accept': 'application/json', 'Content-Type': 'application/x-www-form-urlencoded' },
            credentials: 'same-origin',
            cache: 'no-store',
            body: form.toString()
          });
          const data = await res.json().catch(() => ({}));
          if (!res.ok || data.ok === false) {
            // Show friendly error message
            let errorMsg = 'Failed to send message.';
            if (data.error === 'no_rider_assigned') {
              errorMsg = 'No rider has been assigned to this order yet. Please assign a rider first.';
            } else if (data.error === 'conversation_creation_failed') {
              errorMsg = 'Could not create conversation with rider. Please try again.';
            } else if (data && data.error) {
              errorMsg = `Failed to send: ${data.error}`;
            }
            alert(errorMsg);
            // Reload to show correct state
            await loadRiderThread(currentOrderId);
          } else {
            // Small delay to ensure message is in DB, then refresh
            setTimeout(async () => {
              await loadRiderThread(currentOrderId);
              // Trigger realtime message count update
              if (typeof window.updateMessageCountNow === 'function') {
                window.updateMessageCountNow();
              }
            }, 1000);
          }
        }
      } catch (e) {
        alert('Network error while sending message.');
      }
    }

    if (chatSend) chatSend.addEventListener('click', sendMessage);
    if (chatInput) {
      chatInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') { e.preventDefault(); sendMessage(); }
      });
    }

    // Search functionality
    if (chatSearch) {
      chatSearch.addEventListener('input', (e) => {
        const searchTerm = e.target.value.toLowerCase();
        const items = conversationList.querySelectorAll('.conversation-item');
        items.forEach(item => {
          const buyerName = (item.getAttribute('data-buyer-name') || '').toLowerCase();
          const riderName = (item.getAttribute('data-rider-name') || '').toLowerCase();
          const snippet = (item.querySelector('.convo-snippet')?.textContent || '').toLowerCase();
          const matches = buyerName.includes(searchTerm) || riderName.includes(searchTerm) || snippet.includes(searchTerm);
          item.style.display = matches ? 'flex' : 'none';
        });
      });
    }

    // Expose helpers globally so other modules (e.g., seller_orders.js) can invoke them
    try {
      window.fetchSellerThreads = fetchSellerThreads;
      window.fetchSellerRiderThreads = fetchSellerRiderThreads;
      window.openConversationByBuyer = openConversationByBuyer;
      window.openConversationByOrder = openConversationByOrder;
    } catch {}

    // Fetch threads on page load to show badge even if chat window is not opened
    (async () => {
      await fetchSellerThreads();
      await fetchSellerRiderThreads();
    })();
  }
});
