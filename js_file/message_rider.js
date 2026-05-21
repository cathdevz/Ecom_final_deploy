// Expandable Two-Panel Chat for Rider Pages
// Mirrors seller chat UI but uses rider chat endpoints (order-scoped)
document.addEventListener('DOMContentLoaded', function() {
  const chatTrigger = document.querySelector('.chat-trigger');
  const chatWindow = document.getElementById('chatWindow');
  const conversationList = document.getElementById('conversationList');
  const chatInput = document.getElementById('chatInput');
  const chatSend = document.getElementById('chatSend');
  const chatBody = document.getElementById('chatBody');
  const titleName = document.getElementById('currentSellerName'); // reuse title slot
  const titleAvatar = document.getElementById('currentSellerAvatar'); // reuse avatar slot
  const chatSearch = document.getElementById('chatSearch');
  const chatSidebarClose = document.getElementById('chatSidebarClose');
  const chatMenuBtn = document.getElementById('chatMenuBtn');
  const chatMenuDropdown = document.getElementById('chatMenuDropdown');
  const reportUserBtn = document.getElementById('reportUserBtn');

  // State for rider-side chat
  const threadCacheBuyer = {}; // order_id -> messages (rider<->buyer)
  const threadCacheSeller = {}; // order_id -> messages (rider<->seller)
  let currentOrderId = null;
  let currentMode = 'buyer'; // 'buyer' | 'seller'
  let pollTimer = null;
  let threadsPollTimer = null;
  let timestampUpdateInterval = null;

  // Format timestamp for display
  function formatMessageTime(ts) {
    if (!ts) return '';
    try {
      const date = new Date(ts);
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
      if (currentOrderId) {
        renderMessages(currentOrderId);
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

  function startPolling(orderId) {
    if (pollTimer) clearInterval(pollTimer);
    pollTimer = setInterval(() => {
      if (!currentOrderId) return;
      if (currentMode === 'buyer') loadBuyerThread(currentOrderId); else loadSellerThread(currentOrderId);
    }, 3000);
  }

  function stopPolling() {
    if (pollTimer) {
      clearInterval(pollTimer);
      pollTimer = null;
    }
  }

  async function loadBuyerThread(orderId) {
    if (!orderId) return;
    try {
      const res = await fetch(`/rider/chat/thread?order_id=${encodeURIComponent(orderId)}`, { credentials: 'same-origin', cache: 'no-store' });
      if (res.ok) {
        const data = await res.json().catch(() => null);
        if (data && data.ok && Array.isArray(data.messages)) {
          threadCacheBuyer[orderId] = data.messages.map(m => ({
            from: m.from === 'rider' ? 'user' : 'bot',
            text: m.text,
            sender_name: m.sender_name,
            sender_role: m.from,
            ts: m.ts || null
          }));
          renderMessages(orderId);
        }
      }
    } catch {}
  }

  async function loadSellerThread(orderId) {
    if (!orderId) return;
    try {
      const res = await fetch(`/rider/seller_chat/thread?order_id=${encodeURIComponent(orderId)}`, { credentials: 'same-origin', cache: 'no-store' });
      if (res.ok) {
        const data = await res.json().catch(() => null);
        if (data && data.ok && Array.isArray(data.messages)) {
          threadCacheSeller[orderId] = data.messages.map(m => ({
            from: m.from === 'rider' ? 'user' : 'bot',
            text: m.text,
            sender_name: m.sender_name,
            sender_role: m.from,
            ts: m.ts || null
          }));
          renderMessages(orderId);
        }
      }
    } catch {}
  }

  function renderMessages(orderId) {
    const messages = (currentMode === 'buyer' ? threadCacheBuyer[orderId] : threadCacheSeller[orderId]) || [];
    chatBody.innerHTML = '';
    messages.forEach(msg => {
      const who = msg.from || 'bot';
      const txt = msg.text || '';
      const role = (msg.sender_role || '').toLowerCase();
      const senderName = msg.sender_name || (role === 'buyer' ? 'Buyer' : role === 'seller' ? 'Seller' : 'Rider');
      const senderLabel = role === 'buyer' ? 'BUYER' : role === 'seller' ? 'SELLER' : 'RIDER';
      const timestamp = msg.ts || (msg.created_at ? new Date(msg.created_at).toISOString() : new Date().toISOString());
      const timeDisplay = formatMessageTime(timestamp);
      
      const msgEl = document.createElement('div');
      msgEl.className = `chat-message ${who}`;
      msgEl.innerHTML = `
        <div class="message-content">
          <div class="message-header" style="font-size: 0.75rem; font-weight: 600; margin-bottom: 4px; color: #666;">
            [${senderLabel}] ${senderName}
          </div>
          <p>${txt}</p>
          ${timeDisplay ? `<div class="message-time" style="font-size: 0.5rem; color: rgba(128, 128, 128, 0.7); margin-top: 3px; letter-spacing: 0.2px;">${timeDisplay}</div>` : ''}
        </div>`;
      chatBody.appendChild(msgEl);
    });
    chatBody.scrollTop = chatBody.scrollHeight;
  }

  async function sendMessage() {
    const text = (chatInput && chatInput.value || '').trim();
    if (!text) return;
    if (currentMode === 'buyer' && !currentOrderId) return;
    if (currentMode === 'seller' && !currentOrderId) return;
    chatInput.value = '';
    // Optimistic UI append
    const currentTime = new Date().toISOString();
    if (currentMode === 'buyer') {
      if (!threadCacheBuyer[currentOrderId]) threadCacheBuyer[currentOrderId] = [];
      threadCacheBuyer[currentOrderId].push({ from: 'user', text, sender_role: 'rider', ts: currentTime });
    } else {
      if (!threadCacheSeller[currentOrderId]) threadCacheSeller[currentOrderId] = [];
      threadCacheSeller[currentOrderId].push({ from: 'user', text, sender_role: 'rider', ts: currentTime });
    }
    renderMessages(currentOrderId);
    // Update snippet in list
    try {
      const sel = `[data-order-id='${currentOrderId}']`;
      const item = conversationList && conversationList.querySelector(sel);
      if (item) {
        const snippet = item.querySelector('.convo-snippet');
        if (snippet) snippet.textContent = text.length > 32 ? text.slice(0,31)+'…' : text;
      }
    } catch {}
    // Send to server
    try {
      const form = new URLSearchParams();
      form.set('order_id', String(currentOrderId));
      form.set('text', text);
      const url = currentMode === 'buyer' ? '/rider/chat/send' : '/rider/seller_chat/send';
      const res = await fetch(url, {
        method: 'POST',
        headers: { 'Accept': 'application/json', 'Content-Type': 'application/x-www-form-urlencoded' },
        credentials: 'same-origin',
        cache: 'no-store',
        body: form.toString()
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok || data.ok === false) {
        let errorMsg = 'Failed to send message.';
        if (data.error === 'no_rider_assigned') {
          errorMsg = 'No rider has been assigned to this order yet. Please assign a rider first.';
        } else if (data.error === 'conversation_creation_failed') {
          errorMsg = 'Could not create conversation with rider. Please try again.';
        } else if (data && data.error) {
          errorMsg = `Failed to send: ${data.error}`;
        }
        alert(errorMsg);
      } else {
        // refresh active thread from server to reflect persisted state
        if (currentMode === 'buyer') {
          await loadBuyerThread(currentOrderId);
        } else {
          await loadSellerThread(currentOrderId);
        }
        // Trigger realtime message count update
        if (typeof window.updateMessageCountNow === 'function') {
          setTimeout(() => {
            window.updateMessageCountNow();
          }, 500);
        }
      }
    } catch {}
  }

  async function fetchRiderThreads() {
    try {
      const res = await fetch('/rider/chat/threads', { credentials: 'same-origin', cache: 'no-store' });
      if (!res.ok) return;
      const data = await res.json().catch(() => null);
      if (!data || !data.ok || !Array.isArray(data.items)) return;
      
      data.items.forEach(item => {
        const orderId = String(item.order_id);
        const buyerId = String(item.buyer_id || '');
        const buyerName = item.buyer_name || 'Buyer';
        const buyerAvatarUrl = item.buyer_avatar_url || '';
        const snippet = item.last_text || '';
        const isUnread = item.is_unread === 1;
        
        // Check if buyer conversation already exists for this order
        const existingItem = conversationList.querySelector(`[data-order-id='${orderId}'][data-kind='buyer']`);
        if (existingItem) {
          // Update existing item
          existingItem.style.position = 'relative';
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
          
          // Update buyer ID if available
          if (buyerId) {
            existingItem.setAttribute('data-buyer-id', buyerId);
          }
          
          // Update buyer name and avatar if needed
          const titleEl = existingItem.querySelector('.convo-title');
          if (titleEl && !titleEl.textContent.includes(buyerName)) {
            const avatarEl = existingItem.querySelector('.convo-avatar');
            if (avatarEl) {
              if (buyerAvatarUrl) {
                avatarEl.innerHTML = `<img src="${buyerAvatarUrl}" alt="${buyerName}" style="width:100%;height:100%;object-fit:cover;border-radius:50%;">`;
              } else {
                const initial = (buyerName || 'B').substring(0,1).toUpperCase();
                avatarEl.textContent = initial;
              }
            }
            titleEl.innerHTML = `${buyerName}`;
          }
          return;
        }
        
        // Create new item only if it doesn't exist
        const initial = (buyerName || 'B').substring(0,1).toUpperCase();
        const el = document.createElement('div');
        el.className = 'conversation-item' + (isUnread ? ' unread' : '');
        el.setAttribute('data-order-id', orderId);
        el.setAttribute('data-kind', 'buyer');
        el.setAttribute('data-buyer-name', buyerName);
        el.dataset.unread = isUnread ? 'true' : 'false';
        el.style.position = 'relative';
        if (buyerId) {
          el.setAttribute('data-buyer-id', buyerId);
        }
        
        // Create avatar element - use image if available, otherwise use initial
        let avatarHtml;
        if (buyerAvatarUrl) {
          avatarHtml = `<div class="convo-avatar"><img src="${buyerAvatarUrl}" alt="${buyerName}" style="width:100%;height:100%;object-fit:cover;border-radius:50%;"></div>`;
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
          <span style="font-size:8px;font-weight:600;color:#ffffff;background:rgba(16,185,129,0.15);border:1px solid #10b981;padding:2px 6px;border-radius:6px;margin-left:auto;margin-right:8px;flex-shrink:0;letter-spacing:0.5px;">BUYER</span>
          ${badgeHtml}
        `;
        conversationList.appendChild(el);
      });
      // Update message count badge
      updateMessageBadge();
    } catch {}
  }

  async function fetchRiderSellerThreads() {
    try {
      const res = await fetch('/rider/seller_chat/threads', { credentials: 'same-origin', cache: 'no-store' });
      if (!res.ok) return;
      const data = await res.json().catch(() => null);
      if (!data || !data.ok || !Array.isArray(data.items)) return;
      
      if (!conversationList) return;
      // Preserve active seller selection if any
      const activeSellerEl = conversationList.querySelector(".conversation-item.active[data-kind='seller']");
      const activeSellerId = activeSellerEl ? activeSellerEl.getAttribute('data-seller-id') : null;
      // Remove existing seller items to rebuild deduped list
      const existingSellerItems = conversationList.querySelectorAll(".conversation-item[data-kind='seller']");
      existingSellerItems.forEach(el => el.remove());

      // Group by seller_id, keep latest last_at/order_id per seller
      const bySeller = new Map();
      data.items.forEach(row => {
        const sellerId = String(row.seller_id || '');
        if (!sellerId) return;
        const ts = row.last_at ? Date.parse(row.last_at) || 0 : 0;
        const prev = bySeller.get(sellerId);
        if (!prev || ts > prev.ts) {
          bySeller.set(sellerId, {
            seller_id: sellerId,
            seller_name: row.seller_name || 'Seller',
            seller_avatar_url: row.seller_avatar_url || '',
            order_id: String(row.order_id || ''),
            last_text: row.last_text || '',
            last_at: row.last_at || null,
            is_unread: row.is_unread === 1,
            ts
          });
        }
      });

      bySeller.forEach(item => {
        const isUnread = item.is_unread;
        const initial = (item.seller_name || 'S').substring(0,1).toUpperCase();
        const sellerAvatarUrl = item.seller_avatar_url || '';
        const el = document.createElement('div');
        el.className = 'conversation-item' + (isUnread ? ' unread' : '');
        el.setAttribute('data-kind', 'seller');
        el.setAttribute('data-seller-id', item.seller_id);
        el.setAttribute('data-seller-name', item.seller_name);
        el.setAttribute('data-order-id', item.order_id);
        el.dataset.unread = isUnread ? 'true' : 'false';
        el.style.position = 'relative';
        
        // Create avatar element - use image if available, otherwise use initial
        let avatarHtml;
        if (sellerAvatarUrl) {
          avatarHtml = `<div class="convo-avatar"><img src="${sellerAvatarUrl}" alt="${item.seller_name}" style="width:100%;height:100%;object-fit:cover;border-radius:50%;"></div>`;
        } else {
          avatarHtml = `<div class="convo-avatar">${initial}</div>`;
        }
        
        const badgeHtml = isUnread ? '<div class="convo-unread-badge"></div>' : '';
        const snippetStyle = isUnread ? 'style="color: #ffffff; font-weight: 600;"' : '';
        
        el.innerHTML = `
          ${avatarHtml}
          <div class="convo-details">
            <h4 class="convo-title">${item.seller_name}</h4>
            <p class="convo-snippet" ${snippetStyle}>${item.last_text.length > 32 ? item.last_text.slice(0,31)+'…' : item.last_text}</p>
          </div>
          <span style="font-size:8px;font-weight:600;color:#ffffff;background:rgba(16,185,129,0.15);border:1px solid #10b981;padding:2px 6px;border-radius:6px;margin-left:auto;margin-right:8px;flex-shrink:0;letter-spacing:0.5px;">SELLER</span>
          ${badgeHtml}
        `;
        if (activeSellerId && activeSellerId === item.seller_id) {
          el.classList.add('active');
        }
        conversationList.appendChild(el);
      });
      // Update message count badge
      updateMessageBadge();
    } catch {}
  }

  async function openBuyerConversation(orderId, buyerName) {
    if (!orderId) return;
    
    // Find existing item in list (fetchRiderThreads should have created it)
    let item = conversationList.querySelector(`[data-order-id='${orderId}'][data-kind='buyer']`);
    
    // If not found, create it temporarily
    if (!item) {
      const initial = (buyerName || 'B').substring(0,1).toUpperCase();
      const el = document.createElement('div');
      el.className = 'conversation-item';
      el.setAttribute('data-order-id', orderId);
      el.setAttribute('data-kind', 'buyer');
      el.setAttribute('data-buyer-name', buyerName || 'Buyer');
      el.innerHTML = `
        <div class="convo-avatar">${initial}</div>
        <div class="convo-details">
          <h4 class="convo-title">${buyerName || 'Buyer'}</h4>
          <p class="convo-snippet"></p>
        </div>
        <span style="font-size:8px;font-weight:600;color:#ffffff;background:rgba(16,185,129,0.15);border:1px solid #10b981;padding:2px 6px;border-radius:6px;margin-left:auto;margin-right:8px;flex-shrink:0;letter-spacing:0.5px;">BUYER</span>
      `;
      conversationList.appendChild(el);
      item = el;
    }
    
    // Activate the conversation
    const active = conversationList.querySelector('.active');
    if (active) active.classList.remove('active');
    item.classList.add('active');
    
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
    
    const resolvedBuyerName = item.getAttribute('data-buyer-name') || buyerName || 'Buyer';
    const initial = (resolvedBuyerName || 'B').substring(0,1).toUpperCase();
    if (titleName) titleName.innerHTML = resolvedBuyerName;
    
    // Update title avatar - check if conversation item has an avatar image
    if (titleAvatar) {
      const avatarImg = item.querySelector('.convo-avatar img');
      if (avatarImg) {
        titleAvatar.innerHTML = `<img src="${avatarImg.src}" alt="${resolvedBuyerName}" style="width:100%;height:100%;object-fit:cover;border-radius:50%;">`;
      } else {
        titleAvatar.textContent = initial;
      }
    }

    // Mark as read in database
    (async () => {
      try {
        await fetch(`/rider/chat/mark_read?order_id=${orderId}`, { 
          method: 'POST',
          credentials: 'same-origin'
        });
      } catch (e) {
        console.error('Error marking as read:', e);
      }
    })();

    currentMode = 'buyer';
    currentOrderId = String(orderId);
    await loadBuyerThread(currentOrderId);
    startPolling(currentOrderId);
    startTimestampUpdates();
    if (chatWindow) chatWindow.classList.add('expanded');
    if (chatInput) chatInput.focus();
  }

  async function openSellerConversation(orderId) {
    if (!orderId) return;
    let sellerId = null;
    let sellerName = 'Seller';
    let sellerAvatarUrl = '';
    // Resolve seller identity for this order to dedupe by seller
    try {
      const res = await fetch(`/rider/seller_chat/thread?order_id=${encodeURIComponent(orderId)}`, { credentials: 'same-origin', cache: 'no-store' });
      if (res.ok) {
        const data = await res.json().catch(() => null);
        if (data && data.ok) {
          sellerId = data.seller && data.seller.id ? String(data.seller.id) : null;
          if (data.seller && data.seller.name) sellerName = data.seller.name;
          if (data.seller && data.seller.avatar_url) sellerAvatarUrl = data.seller.avatar_url;
        }
      }
    } catch {}

    // Prefer locate by seller-id
    let item = sellerId ? conversationList.querySelector(`[data-seller-id='${sellerId}'][data-kind='seller']`) : null;
    if (!item) {
      // Fallback by order
      item = conversationList.querySelector(`[data-order-id='${orderId}'][data-kind='seller']`);
    }

    if (!item) {
      // Create seller entry
      const initial = (sellerName || 'S').substring(0,1).toUpperCase();
      const el = document.createElement('div');
      el.className = 'conversation-item';
      el.setAttribute('data-kind', 'seller');
      if (sellerId) el.setAttribute('data-seller-id', sellerId);
      el.setAttribute('data-seller-name', sellerName);
      el.setAttribute('data-order-id', String(orderId));
      
      // Create avatar element - use image if available, otherwise use initial
      let avatarHtml;
      if (sellerAvatarUrl) {
        avatarHtml = `<div class="convo-avatar"><img src="${sellerAvatarUrl}" alt="${sellerName}" style="width:100%;height:100%;object-fit:cover;border-radius:50%;"></div>`;
      } else {
        avatarHtml = `<div class="convo-avatar">${initial}</div>`;
      }
      
      el.innerHTML = `
        ${avatarHtml}
        <div class="convo-details">
          <h4 class="convo-title">${sellerName}</h4>
          <p class="convo-snippet"></p>
        </div>
        <span style="font-size:8px;font-weight:600;color:#ffffff;background:rgba(16,185,129,0.15);border:1px solid #10b981;padding:2px 6px;border-radius:6px;margin-left:auto;margin-right:8px;flex-shrink:0;letter-spacing:0.5px;">SELLER</span>
      `;
      conversationList.insertBefore(el, conversationList.firstChild);
      item = el;
    } else {
      // Update context for existing seller entry
      item.setAttribute('data-order-id', String(orderId));
      if (sellerId) item.setAttribute('data-seller-id', sellerId);
      if (sellerName) item.setAttribute('data-seller-name', sellerName);
      const titleEl = item.querySelector('.convo-title');
      const avatarEl = item.querySelector('.convo-avatar');
      const initial = (sellerName || 'S').substring(0,1).toUpperCase();
      if (titleEl) titleEl.innerHTML = `${sellerName}`;
      if (avatarEl) {
        if (sellerAvatarUrl) {
          avatarEl.innerHTML = `<img src="${sellerAvatarUrl}" alt="${sellerName}" style="width:100%;height:100%;object-fit:cover;border-radius:50%;">`;
        } else {
          avatarEl.textContent = initial;
        }
      }
    }

    // Activate
    if (item) {
      const active = conversationList.querySelector('.active');
      if (active) active.classList.remove('active');
      item.classList.add('active');
      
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
      
      const initial = (sellerName || 'S').substring(0,1).toUpperCase();
      if (titleName) titleName.innerHTML = sellerName;
      
      // Update title avatar - check if conversation item has an avatar image
      if (titleAvatar) {
        const avatarImg = item.querySelector('.convo-avatar img');
        if (avatarImg) {
          titleAvatar.innerHTML = `<img src="${avatarImg.src}" alt="${sellerName}" style="width:100%;height:100%;object-fit:cover;border-radius:50%;">`;
        } else {
          titleAvatar.textContent = initial;
        }
      }
    }

    // Mark as read in database
    (async () => {
      try {
        await fetch(`/rider/seller_chat/mark_read?order_id=${orderId}`, { 
          method: 'POST',
          credentials: 'same-origin'
        });
      } catch (e) {
        console.error('Error marking as read:', e);
      }
    })();

    currentMode = 'seller';
    currentOrderId = String(orderId);
    await loadSellerThread(currentOrderId);
    startPolling(currentOrderId);
    startTimestampUpdates();
    if (chatWindow) chatWindow.classList.add('expanded');
    if (chatInput) chatInput.focus();
  }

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

  if (chatTrigger && chatWindow) {
    chatTrigger.addEventListener('click', async () => {
      const willOpen = !chatWindow.classList.contains('active');
      chatWindow.classList.toggle('active');
      // Always refresh threads when opening
      await fetchRiderThreads();
      await fetchRiderSellerThreads();
      // Auto-refresh thread lists while window is open
      if (willOpen) {
        if (threadsPollTimer) clearInterval(threadsPollTimer);
        threadsPollTimer = setInterval(() => { fetchRiderThreads(); fetchRiderSellerThreads(); }, 5000);
        showChatBackdrop();
      } else {
        if (threadsPollTimer) { clearInterval(threadsPollTimer); threadsPollTimer = null; }
        hideChatBackdrop();
      }
    });
    function closeChatWindowUI() {
      chatWindow.classList.remove('active');
      chatWindow.classList.remove('expanded');
      stopPolling();
      stopTimestampUpdates();
      if (threadsPollTimer) { clearInterval(threadsPollTimer); threadsPollTimer = null; }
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

    // Report user functionality - Use event delegation as fallback
    async function handleReportClick(e) {
      console.log('Report button clicked!');
        e.preventDefault();
        e.stopPropagation();
        
        // Close the menu
        if (chatMenuDropdown) chatMenuDropdown.classList.remove('active');
        
        // Get the current user being chatted with
        let reportedUserId = null;
        let reportedUserName = null;
        let reportedUserType = null;
        
        console.log('Current mode:', currentMode, 'Current order ID:', currentOrderId);
        
        if (currentMode === 'buyer' && currentOrderId) {
          // For buyer reports, we need the buyer_id, not order_id
          const item = conversationList.querySelector(`[data-order-id='${currentOrderId}'][data-kind='buyer']`);
          if (item) {
            const buyerId = item.getAttribute('data-buyer-id');
            if (buyerId) {
              reportedUserId = buyerId;
              reportedUserName = item.getAttribute('data-buyer-name') || 'Buyer';
              reportedUserType = 'buyer';
            }
          }
        } else if (currentMode === 'seller' && currentOrderId) {
          // For seller reports, we need the seller_id, not order_id
          const item = conversationList.querySelector(`[data-order-id='${currentOrderId}'][data-kind='seller']`);
          if (item) {
            const sellerId = item.getAttribute('data-seller-id');
            if (sellerId) {
              reportedUserId = sellerId;
              reportedUserName = item.getAttribute('data-seller-name') || 'Seller';
              reportedUserType = 'seller';
            }
          }
        }
        
        if (!reportedUserId) {
          console.log('No reported user ID found. Showing error.');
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
        if (!modal) {
          console.error('Report modal not found in DOM');
          alert('Report modal not found. Please refresh the page.');
          return;
        }
        
        const violationTypeSelect = document.getElementById('violationType');
        const reportedUserIdInput = document.getElementById('reportedUserId');
        const reportedUserTypeInput = document.getElementById('reportedUserType');
        const descriptionInput = document.getElementById('description');
        
        if (!violationTypeSelect || !reportedUserIdInput || !reportedUserTypeInput || !descriptionInput) {
          console.error('Report form elements not found:', {
            violationTypeSelect: !!violationTypeSelect,
            reportedUserIdInput: !!reportedUserIdInput,
            reportedUserTypeInput: !!reportedUserTypeInput,
            descriptionInput: !!descriptionInput
          });
          alert('Report form elements not found. Please refresh the page.');
          return;
        }
        
        // Set form values
        reportedUserIdInput.value = reportedUserId;
        reportedUserTypeInput.value = reportedUserType;
        descriptionInput.value = '';
        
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
        
        const sellerViolations = [
          'Seller sends wrong or damaged items',
          'Seller refuses to accept returns for valid reasons',
          'Seller provides poor quality products',
          'Seller is unresponsive to messages',
          'Seller cancels orders without valid reason',
          'Seller uses misleading product descriptions',
          'Seller sends incomplete orders',
          'Seller does not honor warranty',
          'Seller is rude or unprofessional',
          'Seller asks for additional payment after order'
        ];
        
        // Add the appropriate violations based on user type
        const violations = reportedUserType === 'buyer' ? buyerViolations : sellerViolations;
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
        document.body.style.overflow = 'hidden';
        modal.focus(); // Focus the modal for keyboard navigation
        console.log('Modal display:', modal.style.display, 'Modal classList:', modal.classList.toString());
        
        // The actual form submission is handled by the form's submit event listener below
    }
    
    // Attach event listener to button if it exists
    console.log('Report button found:', !!reportUserBtn, reportUserBtn);
    if (reportUserBtn) {
      reportUserBtn.addEventListener('click', handleReportClick);
      console.log('Event listener attached to report button');
    } else {
      // Fallback: Use event delegation on document (button might be dynamically created)
      console.log('Report button not found, using event delegation');
      document.addEventListener('click', function(e) {
        const btn = e.target.closest('#reportUserBtn');
        if (btn) {
          console.log('Report button clicked via delegation');
          handleReportClick(e);
        }
      });
    }

    if (conversationList) {
      conversationList.addEventListener('click', (e) => {
        const item = e.target.closest('.conversation-item');
        if (!item) return;
        const orderId = item.getAttribute('data-order-id');
        const kind = item.getAttribute('data-kind') || 'buyer';
        if (orderId) {
          if (kind === 'seller') openSellerConversation(orderId); else openBuyerConversation(orderId);
        }
      });
    }

    // Search across buyer and seller conversations
    if (chatSearch) {
      chatSearch.addEventListener('input', (e) => {
        const searchTerm = e.target.value.toLowerCase();
        const items = conversationList.querySelectorAll('.conversation-item');
        items.forEach(item => {
          const name = (
            item.getAttribute('data-buyer-name') ||
            item.getAttribute('data-seller-name') ||
            ''
          ).toLowerCase();
          const snippet = (item.querySelector('.convo-snippet')?.textContent || '').toLowerCase();
          item.style.display = (name.includes(searchTerm) || snippet.includes(searchTerm)) ? 'flex' : 'none';
        });
      });
    }

    // Wire send controls
    if (chatSend) chatSend.addEventListener('click', sendMessage);
    if (chatInput) {
      chatInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') { e.preventDefault(); sendMessage(); }
      });
    }
    
    // Close modal when clicking outside
    window.addEventListener('click', (e) => {
      const modal = document.getElementById('reportModal');
      if (e.target === modal) {
        modal.classList.remove('active');
        modal.style.display = 'none';
        document.body.style.overflow = 'auto';
      }
    });
    
    // Close modal with Escape key
    document.addEventListener('keydown', (e) => {
      const modal = document.getElementById('reportModal');
      if (e.key === 'Escape' && modal && (modal.classList.contains('active') || modal.style.display === 'flex')) {
        modal.classList.remove('active');
        modal.style.display = 'none';
        document.body.style.overflow = 'auto';
      }
    });
    
    // Handle report form submission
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

    const reportForm = document.getElementById('reportForm');
    if (reportForm) {
      reportForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        // Read values by element IDs (fields may lack name attributes)
        const errorMsg = document.getElementById('reportError');
        const reportedUserId = document.getElementById('reportedUserId')?.value || '';
        const reportedUserType = document.getElementById('reportedUserType')?.value || '';
        const violationType = (document.getElementById('violationType')?.value || '').trim();
        const description = (document.getElementById('description')?.value || '').toString().trim();
        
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
          } else {
            alert('Please provide a description for your report');
          }
          return;
        }
        
        const submitBtn = reportForm.querySelector('button[type="submit"]');
        const originalText = submitBtn ? submitBtn.innerHTML : '';
        
        try {
          // Show loading state
          if (submitBtn) {
            submitBtn.disabled = true;
            submitBtn.innerHTML = 'Submitting...';
          }
          
          const reason = `${violationType || 'Report'}: ${description}`.trim();
          const context = reportedUserType ? `type:${reportedUserType}` : '';
          const response = await fetch('/api/report-user', {
            method: 'POST',
            credentials: 'same-origin',
            headers: {
              'Content-Type': 'application/json',
              'Accept': 'application/json',
            },
            body: JSON.stringify({
              reported_user_id: Number(reportedUserId),
              reason: reason,
              context: context
            })
          });
          
          const data = await response.json().catch(() => ({}));
          
          if (response.ok && data && data.success) {
            // Close modal and show toast notification
            const form = e.target;
            form.reset();
            const modal = document.getElementById('reportModal');
            if (modal) {
              modal.classList.remove('active');
              modal.style.display = 'none';
              document.body.style.overflow = 'auto';
            }
            showSuccessToast();
          } else {
            throw new Error(data.message || 'Failed to submit report');
          }
        } catch (error) {
          console.error('Error submitting report:', error);
          const errorMsg = document.getElementById('reportError');
          if (errorMsg) {
            errorMsg.textContent = error.message || 'Failed to submit report. Please try again.';
            errorMsg.style.display = 'block';
          } else {
            alert(error.message || 'Failed to submit report. Please try again.');
          }
        } finally {
          // Reset button state
          if (submitBtn) {
            submitBtn.disabled = false;
            submitBtn.innerHTML = originalText;
          }
        }
      });
    }
    
    // Close modal when clicking the close button
    const closeButtons = document.querySelectorAll('.close-modal');
    closeButtons.forEach(button => {
      button.addEventListener('click', () => {
        const modal = button.closest('.modal') || document.getElementById('reportModal');
        if (modal) {
          modal.classList.remove('active');
          modal.style.display = 'none';
          document.body.style.overflow = 'auto';
        }
      });
    });
    
    // Close modal when clicking outside
    window.addEventListener('click', (event) => {
      const modals = document.querySelectorAll('.modal');
      modals.forEach(modal => {
        if (event.target === modal) {
          modal.style.display = 'none';
          // Reset form when closing
          const form = modal.querySelector('form');
          if (form) form.reset();
        }
      });
    });

    // Expose helpers globally so other modules (e.g., rider_orders.js) can invoke them
    try {
      window.fetchRiderThreads = fetchRiderThreads;
      window.fetchRiderSellerThreads = fetchRiderSellerThreads;
      window.openConversationByBuyer = openBuyerConversation;
      window.openConversationByOrder = openSellerConversation;
      window.openBuyerConversation = openBuyerConversation;
      window.openSellerConversation = openSellerConversation;
    } catch {}
    
    // Fetch threads on page load to show badge even if chat window is not opened
    (async () => {
      await fetchRiderThreads();
      await fetchRiderSellerThreads();
    })();
    
    function showSuccessMessage() {
      let successModal = document.getElementById('successModal');
      if (!successModal) {
        successModal = document.createElement('div');
        successModal.id = 'successModal';
        successModal.style.cssText = 'position:fixed;top:20px;right:20px;background-color:#10b981;color:#fff;padding:12px 20px;border-radius:6px;box-shadow:0 4px 12px rgba(0,0,0,0.15);z-index:10001;font-weight:500;font-size:14px;';
        document.body.appendChild(successModal);
      }
      successModal.textContent = 'Report Successful';
      successModal.classList.add('show');
      successModal.style.display = 'block';
      setTimeout(() => {
        successModal.classList.remove('show');
        successModal.style.display = 'none';
      }, 3000);
    }
  }
  
  });
