// Buyer Message Chat System
function toggleChatWindow() {
  const chatWindow = document.getElementById('chatWindow');
  if (chatWindow) {
    const isActive = chatWindow.classList.contains('active');
    chatWindow.classList.toggle('active');
    if (!isActive) {
      // Opening - show backdrop
      showChatBackdrop();
    } else {
      // Closing - hide backdrop
      hideChatBackdrop();
    }
  }
}

// Initialize chat system after DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
  console.log('DOM loaded, initializing chat system...');
  
  // Add click event listener to chat trigger buttons
  const chatTriggers = document.querySelectorAll('.chat-trigger');
  console.log('Found chat triggers:', chatTriggers.length);
  
  chatTriggers.forEach(trigger => {
    console.log('Adding click listener to trigger:', trigger);
    trigger.addEventListener('click', function(e) {
      console.log('Chat trigger clicked!');
      e.preventDefault();
      e.stopPropagation();
      
      // Check if this trigger has a specific seller ID
      const sellerId = this.getAttribute('data-seller-id');
      console.log('Seller ID from trigger:', sellerId);
      
      if (sellerId) {
        // Open chat window and load this seller's conversation
        const chatWindow = document.getElementById('chatWindow');
        if (chatWindow) {
          chatWindow.classList.add('active', 'expanded');
          showChatBackdrop();
        }
        // Open the specific seller's conversation (with a small delay to ensure list is loaded)
        setTimeout(() => {
          openConversation(sellerId);
        }, 100);
      } else {
        // Just toggle the window (default behavior)
        toggleChatWindow();
      }
    });
  });

  const conversationList = document.getElementById('conversationList');
  const chatInput = document.getElementById('chatInput');
  const chatSend = document.getElementById('chatSend');
  const chatBody = document.getElementById('chatBody');
  const currentSellerName = document.getElementById('currentSellerName');
  const currentSellerAvatar = document.getElementById('currentSellerAvatar');
  const chatSearch = document.getElementById('chatSearch');
  const chatMenuBtn = document.getElementById('chatMenuBtn');
  const chatMenuDropdown = document.getElementById('chatMenuDropdown');
  const reportUserBtn = document.getElementById('reportUserBtn');
  const chatSidebarClose = document.getElementById('chatSidebarClose');

  // Optional local fallback when offline; do not pre-seed with fake sellers
  const messageStore = {};

  let currentSellerId = null;
  let currentRiderId = null; // when rider chat is active, this holds rider_id
  let currentRiderOrderId = null; // order_id for sending messages
  let currentMode = 'seller'; // 'seller' | 'rider'

  const apiThreads = {}; // seller threads cache: seller_id -> messages
  const apiThreadsRider = {}; // rider threads cache: rider_id -> messages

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
        if (/[zZ]$|[+\-]\d{2}:?\d{2}$/.test(str)) return new Date(str);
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

  function renderRiderMessages(riderId) {
    if (!chatBody) return;
    const apiMsgs = apiThreadsRider[riderId] || [];
    chatBody.innerHTML = '';
    apiMsgs.forEach(msg => {
      const who = msg.from === 'buyer' ? 'user' : 'bot';
      const role = msg.sender_role || (msg.from === 'buyer' ? 'buyer' : 'rider');
      const txt = msg.text || msg.body || '';
      const senderName = msg.sender_name || (role === 'buyer' ? 'Buyer' : 'Rider');
      const senderLabel = role === 'buyer' ? 'BUYER' : 'RIDER';
      const timestamp = msg.ts || (msg.created_at ? new Date(msg.created_at).toISOString() : new Date().toISOString());
      const timeDisplay = formatMessageTime(timestamp);
      
      const msgEl = document.createElement('div');
      msgEl.className = `chat-message ${who}`;
      
      // Check if message contains product/order reference with image
      let contentHtml = `<p>${txt}</p>`;
      
      // If message contains image data (from server), display it
      const previewImageUrl = msg.order_image_url || msg.product_image_url;
      if (previewImageUrl) {
        contentHtml = `
          <div style="margin-bottom: 8px; border-radius: 8px; overflow: hidden; background: rgba(255,255,255,0.05);">
            <img src="${previewImageUrl}" alt="Order preview" style="width: 100%; max-width: 200px; max-height: 200px; object-fit: cover; display: block;">
            ${msg.product_name ? `<div style="padding: 8px; font-size: 12px; font-weight: 600; color: rgba(255,255,255,0.9);">${msg.product_name}</div>` : ''}
          </div>
          <p>${txt}</p>
        `;
      }
      
      msgEl.innerHTML = `
        <div class="message-content">
          <div class="message-header" style="font-size: 0.65rem; font-weight: 600; margin-bottom: 4px; color: rgba(255, 255, 255, 0.5); letter-spacing: 0.5px;">
            [${senderLabel}] ${senderName}
          </div>
          ${contentHtml}
          ${timeDisplay ? `<div class="message-time" style="font-size: 0.5rem; color: rgba(255, 255, 255, 0.4); margin-top: 3px; letter-spacing: 0.2px;">${timeDisplay}</div>` : ''}
        </div>`;
      chatBody.appendChild(msgEl);
    });
    chatBody.scrollTop = chatBody.scrollHeight;
  }

  async function loadRiderThread(riderId) {
    console.log('[loadRiderThread] Loading thread for rider:', riderId);
    try {
      const res = await fetch(`/buyer/rider_chat/thread?rider_id=${encodeURIComponent(riderId)}`, { credentials: 'same-origin', cache: 'no-store' });
      console.log('[loadRiderThread] Response status:', res.status);
      if (!res.ok) {
        console.error('[loadRiderThread] Request failed:', res.status);
        return;
      }
      const data = await res.json().catch(() => null);
      console.log('[loadRiderThread] Data received:', data);
      if (data && data.ok && Array.isArray(data.messages)) {
        apiThreadsRider[riderId] = data.messages.map(m => ({
          from: m.from,
          text: m.text,
          sender_name: m.sender_name,
          sender_role: m.from,
          ts: m.ts || null
        }));
        console.log('[loadRiderThread] Messages loaded:', apiThreadsRider[riderId].length);
        renderRiderMessages(riderId);
        // Update snippet
        try {
          const last = apiThreadsRider[riderId].length ? apiThreadsRider[riderId][apiThreadsRider[riderId].length - 1] : null;
          if (last && conversationList) {
            const item = conversationList.querySelector(`[data-rider-id='${riderId}']`);
            if (item) {
              const snippet = item.querySelector('.convo-snippet');
              if (snippet) snippet.textContent = last.text.length > 28 ? last.text.slice(0, 27) + '…' : last.text;
            }
          }
        } catch (e) {
          console.error('[loadRiderThread] Error updating snippet:', e);
        }
      } else {
        console.error('[loadRiderThread] Invalid data format:', data);
      }
    } catch (e) {
      console.error('[loadRiderThread] Error:', e);
    }
  }

  async function fetchBuyerThreadsIfAny() {
    // Only for buyer side; silently ignore if endpoint not available or unauthorized
    try {
      const res = await fetch('/buyer/chat/threads', { credentials: 'same-origin', cache: 'no-store' });
      if (!res.ok) return;
      const data = await res.json().catch(() => null);
      if (!data || !data.ok || !Array.isArray(data.items)) return;
      if (!conversationList) return;
      
      // Store the currently active seller/rider ID before clearing
      const activeItem = conversationList.querySelector('.active');
      const activeId = activeItem ? (activeItem.dataset.sellerId || activeItem.dataset.riderId) : null;
      const isActiveRider = activeItem ? !!activeItem.dataset.riderId : false;
      
      // Clear existing conversations
      conversationList.innerHTML = '';
      
      // Process all conversations (both seller and rider)
      data.items.forEach(item => {
        const isRider = item.chat_type === 'rider';
        const id = isRider ? String(item.rider_id) : String(item.seller_id);
        const name = isRider ? (item.rider_name || 'Rider') : (item.seller_name || 'Seller');
        const snippet = item.last_text || ''; // Empty by default
        const lastFrom = item.last_from || '';
        const lastAt = item.last_at || '';
        
        // Skip if already exists (shouldn't happen since we cleared the list)
        const existing = isRider 
          ? conversationList.querySelector(`[data-rider-id='${id}']`)
          : conversationList.querySelector(`[data-seller-id='${id}']`);
        if (existing) return;
        
        const el = document.createElement('div');
        el.className = 'conversation-item';
        
        if (isRider) {
          el.setAttribute('data-rider-id', id);
          el.setAttribute('data-rider-name', name);
        } else {
          el.setAttribute('data-seller-id', id);
          el.setAttribute('data-seller-name', name);
        }
        
        const initial = (name || (isRider ? 'R' : 'S')).substring(0,1).toUpperCase();
        const roleBadge = isRider 
          ? '<span style="font-size:8px;font-weight:700;color:rgba(255,255,255,0.6);background:rgba(59,130,246,0.15);padding:1px 5px;border-radius:3px;margin-left:6px;border:1px solid rgba(59,130,246,0.25);letter-spacing:0.2px;">RIDER</span>' 
          : '<span style="font-size:8px;font-weight:700;color:rgba(255,255,255,0.6);background:rgba(16,185,129,0.15);padding:1px 5px;border-radius:3px;margin-left:6px;border:1px solid rgba(16,185,129,0.25);letter-spacing:0.2px;">SELLER</span>';
        
        // Create avatar element - use image if available, otherwise use initial
        let avatarHtml;
        const avatarUrl = isRider ? '' : (item.seller_avatar_url || ''); // Only sellers have avatars for now
        if (avatarUrl) {
          avatarHtml = `<img src="${avatarUrl}" alt="${name}" class="convo-avatar" style="object-fit: cover;">`;
        } else {
          avatarHtml = `<div class="convo-avatar">${initial}</div>`;
        }
        
        el.innerHTML = `
          ${avatarHtml}
          <div class="convo-details">
            <h4 class="convo-title">${name}</h4>
            <p class="convo-snippet">${snippet ? (snippet.length > 32 ? snippet.slice(0,31)+'…' : snippet) : ''}</p>
          </div>
          ${roleBadge}
          <div class="convo-unread-badge" style="display: none; width: 12px; height: 12px; background: #ffffff; border-radius: 50%; margin-left: 8px; flex-shrink: 0;"></div>
        `;
        
        // Check if message is unread (from server: is_unread=1 means unread)
        const isUnread = item.is_unread === 1;
        if (isUnread) {
          el.classList.add('unread');
          const badge = el.querySelector('.convo-unread-badge');
          if (badge) badge.style.display = 'block';
        }
        
        // Store unread state on element
        el.dataset.unread = isUnread ? 'true' : 'false';
        
        // Add click handler for opening conversation
        el.addEventListener('click', (e) => {
          e.preventDefault();
          e.stopPropagation();
          
          // Remove active class from all items
          document.querySelectorAll('.conversation-item').forEach(item => {
            item.classList.remove('active');
          });
          
          // Add active class to clicked item
          el.classList.add('active');
          
          // Mark as read in UI
          el.classList.remove('unread');
          el.dataset.unread = 'false';
          const badge = el.querySelector('.convo-unread-badge');
          if (badge) badge.style.display = 'none';
          updateMessageBadge();
          
          // Mark as read in database (mark all messages in this conversation as read on buyer's side)
          (async () => {
            try {
              if (isRider) {
                await fetch(`/buyer/rider_chat/mark_read?rider_id=${id}`, { 
                  method: 'POST',
                  credentials: 'same-origin'
                });
              } else {
                await fetch(`/chat/mark_read?seller_id=${id}`, { 
                  method: 'POST',
                  credentials: 'same-origin'
                });
              }
            } catch (e) {
              console.error('Error marking as read:', e);
            }
          })();
          
          if (isRider) {
            if (typeof openRiderConversation === 'function') {
              openRiderConversation(id);
            }
          } else {
            if (typeof openConversation === 'function') {
              openConversation(id);
            }
          }
        });
        
        // Add click handler to avatar only for sellers to navigate to shop
        if (!isRider) {
          const avatar = el.querySelector('.convo-avatar');
          
          if (avatar) {
            avatar.style.cursor = 'pointer';
            avatar.addEventListener('click', (e) => {
              e.preventDefault();
              e.stopPropagation();
              window.location.href = `/seller/${id}`;
            });
          }
        }
        
        conversationList.appendChild(el);
      });
      
      // Conversations are already sorted by most recent from the server
      // No need to re-sort, just keep the order as returned
      
      // Re-apply active class to the previously active conversation
      if (activeId) {
        const selector = isActiveRider ? `[data-rider-id='${activeId}']` : `[data-seller-id='${activeId}']`;
        const activeElement = conversationList.querySelector(selector);
        if (activeElement) {
          activeElement.classList.add('active');
        }
      }
      
      // Update message count badge
      updateMessageBadge();
    } catch (e) {
      console.error('Error fetching buyer threads:', e);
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
      badge.style.display = 'block';
    } else {
      badge.style.display = 'none';
    }
    
    // Sync with localStorage and broadcast to other tabs
    localStorage.setItem('message_count_updated', JSON.stringify({ count: unreadCount, timestamp: Date.now() }));
    
    // Broadcast to other tabs using BroadcastChannel if available
    if (typeof BroadcastChannel !== 'undefined') {
      try {
        const channel = new BroadcastChannel('message_count');
        channel.postMessage({ count: unreadCount });
      } catch (e) {
        console.error('BroadcastChannel error:', e);
      }
    }
  }

  // Removed fetchBuyerRiderThreadsIfAny function as it's no longer needed

  function renderMessages(sellerId) {
    if (!chatBody) return;
    const apiMsgs = apiThreads[sellerId];
    const messages = apiMsgs && Array.isArray(apiMsgs) ? apiMsgs : (messageStore[sellerId] || []);
    chatBody.innerHTML = '';
    messages.forEach(msg => {
      const who = msg.from || 'bot';  // 'user' or 'bot' for CSS class
      const role = msg.sender_role || (msg.from === 'user' ? 'buyer' : 'seller');  // actual role
      const txt = msg.text || msg.body || '';
      const senderName = msg.sender_name || (role === 'buyer' ? 'Buyer' : 'Seller');
      const senderLabel = role === 'buyer' ? 'BUYER' : 'SELLER';
      const timestamp = msg.ts || (msg.created_at ? new Date(msg.created_at).toISOString() : new Date().toISOString());
      const timeDisplay = formatMessageTime(timestamp);
      
      const msgEl = document.createElement('div');
      msgEl.className = `chat-message ${who}`;
      msgEl.innerHTML = `
        <div class="message-content">
          <div class="message-header" style="font-size: 0.65rem; font-weight: 600; margin-bottom: 4px; color: rgba(255, 255, 255, 0.5); letter-spacing: 0.5px;">
            [${senderLabel}] ${senderName}
          </div>
          <p>${txt}</p>
          ${timeDisplay ? `<div class="message-time" style="font-size: 0.5rem; color: rgba(255, 255, 255, 0.4); margin-top: 3px; letter-spacing: 0.2px;">${timeDisplay}</div>` : ''}
        </div>`;
      chatBody.appendChild(msgEl);
    });
    chatBody.scrollTop = chatBody.scrollHeight;
  }

  async function loadThread(sellerId) {
    try {
      const res = await fetch(`/chat/thread?seller_id=${encodeURIComponent(sellerId)}`, { credentials: 'same-origin', cache: 'no-store' });
      if (!res.ok) return;
      const data = await res.json().catch(() => null);
      if (data && data.ok && Array.isArray(data.messages)) {
        apiThreads[sellerId] = data.messages.map(m => ({ 
          from: m.from === 'buyer' ? 'user' : 'bot', 
          text: m.text,
          sender_name: m.sender_name,
          sender_role: m.from,
          ts: m.ts || null
        }));
        renderMessages(sellerId);
        // Update snippet with latest message
        try {
          const last = apiThreads[sellerId].length ? apiThreads[sellerId][apiThreads[sellerId].length - 1] : null;
          if (last && conversationList) {
            const item = conversationList.querySelector(`[data-seller-id='${sellerId}']`);
            if (item) {
              const snippet = item.querySelector('.convo-snippet');
              if (snippet) snippet.textContent = last.text.length > 28 ? last.text.slice(0, 27) + '…' : last.text;
            }
          }
        } catch {}
      }
    } catch {}
  }

  let pollTimer = null;
  let threadsPollTimer = null;

  function startPolling(sellerId) {
    if (pollTimer) clearInterval(pollTimer);
    // Auto-refresh messages every 3 seconds
    pollTimer = setInterval(() => loadThread(sellerId), 3000);
  }

  function stopPolling() {
    if (pollTimer) {
      clearInterval(pollTimer);
      pollTimer = null;
    }
  }

  function openConversation(sellerId) {
    const chatWindow = document.getElementById('chatWindow');
    if (!conversationList || !chatWindow) return;
    const sellerItem = conversationList.querySelector(`[data-seller-id='${sellerId}']`);
    if (!sellerItem) return;

    if (conversationList.querySelector('.active')) {
      conversationList.querySelector('.active').classList.remove('active');
    }
    sellerItem.classList.add('active');

    const sellerName = sellerItem.dataset.sellerName;
    if(currentSellerName) {
      currentSellerName.textContent = sellerName;
      // Name is not clickable, only avatar
      currentSellerName.style.cursor = 'default';
      currentSellerName.onclick = null;
    }
    
    // Check if item has an avatar image
    const avatarImg = sellerItem.querySelector('.convo-avatar[src]'); // img tag with src attribute
    if (currentSellerAvatar) {
      if (avatarImg) {
        // Replace text with image (chat header uses 40px as per CSS)
        currentSellerAvatar.innerHTML = `<img src="${avatarImg.src}" alt="${sellerName}" class="convo-avatar" style="object-fit: cover;">`;
      } else {
        const sellerAvatarInitial = sellerItem.querySelector('.convo-avatar').textContent;
        currentSellerAvatar.textContent = sellerAvatarInitial;
      }
      // Make avatar clickable to navigate to seller shop
      currentSellerAvatar.style.cursor = 'pointer';
      currentSellerAvatar.onclick = (e) => {
        e.preventDefault();
        e.stopPropagation();
        window.location.href = `/seller/${sellerId}`;
      };
    }

    currentMode = 'seller';
    currentRiderId = null;
    currentRiderOrderId = null;
    currentSellerId = sellerId;
    renderMessages(sellerId);
    loadThread(sellerId);
    startPolling(sellerId);
    
    // Start threads polling for real-time conversation list updates
    if (threadsPollTimer) clearInterval(threadsPollTimer);
    threadsPollTimer = setInterval(() => { fetchBuyerThreadsIfAny(); }, 5000);
    
    // Ensure window is active and backdrop is shown
    if (!chatWindow.classList.contains('active')) {
      chatWindow.classList.add('active');
    }
    chatWindow.classList.add('expanded');
    showChatBackdrop();
    if (chatInput) chatInput.focus();
    
    // Start real-time timestamp updates
    startTimestampUpdates();
    
    // Save state for page refresh
    sessionStorage.setItem('chatWindowOpen', 'true');
    sessionStorage.setItem('lastSellerId', sellerId);
  }

  function openRiderConversation(riderId, orderId) {
    console.log('[openRiderConversation] Opening conversation for rider:', riderId, 'order:', orderId);
    const chatWindow = document.getElementById('chatWindow');
    if (!conversationList || !chatWindow) {
      console.error('[openRiderConversation] Missing chatWindow or conversationList');
      return;
    }
    const item = conversationList.querySelector(`[data-rider-id='${riderId}']`);
    if (!item) {
      console.error('[openRiderConversation] Conversation item not found for rider:', riderId);
      return;
    }

    const active = conversationList.querySelector('.active');
    if (active) active.classList.remove('active');
    item.classList.add('active');

    const riderName = item.getAttribute('data-rider-name') || 'Rider';
    if(currentSellerName) {
      currentSellerName.textContent = riderName;
      // Disable click for rider (not clickable)
      currentSellerName.style.cursor = 'default';
      currentSellerName.onclick = null;
    }
    
    // For riders, we currently don't have avatar support, so use initials
    const riderAvatarInitial = item.querySelector('.convo-avatar').textContent;
    if(currentSellerAvatar) {
      currentSellerAvatar.textContent = riderAvatarInitial;
      // Disable click for rider (not clickable)
      currentSellerAvatar.style.cursor = 'default';
      currentSellerAvatar.onclick = null;
    }

    currentMode = 'rider';
    currentSellerId = null;
    currentRiderId = String(riderId);
    currentRiderOrderId = orderId ? String(orderId) : null;
    console.log('[openRiderConversation] Set currentRiderId:', currentRiderId, 'currentRiderOrderId:', currentRiderOrderId);
    renderRiderMessages(currentRiderId);
    loadRiderThread(currentRiderId);
    // Poll rider thread every 3s
    if (pollTimer) clearInterval(pollTimer);
    pollTimer = setInterval(() => loadRiderThread(currentRiderId), 3000);
    
    // Start threads polling for real-time conversation list updates
    if (threadsPollTimer) clearInterval(threadsPollTimer);
    threadsPollTimer = setInterval(() => { fetchBuyerThreadsIfAny(); }, 5000);
    
    // Ensure window is active and backdrop is shown
    if (!chatWindow.classList.contains('active')) {
      chatWindow.classList.add('active');
    }
    chatWindow.classList.add('expanded');
    showChatBackdrop();
    if (chatInput) chatInput.focus();
    
    // Start real-time timestamp updates
    startTimestampUpdates();
    
    sessionStorage.setItem('chatWindowOpen', 'true');
    sessionStorage.setItem('lastRiderId', currentRiderId);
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
  if (chatMenuDropdown && chatMenuBtn) {
    document.addEventListener('click', (e) => {
      if (!chatMenuBtn.contains(e.target) && !chatMenuDropdown.contains(e.target)) {
        chatMenuDropdown.classList.remove('active');
      }
    });
  }

  // Initialize report modal functionality
  const reportModal = document.getElementById('reportModal');
  const reportForm = document.getElementById('reportForm');
  
  // Function to show the report modal with smooth animation
  function showReportModal(userId, userName, userType) {
    if (!reportModal) return;
    
    // Set the reported user info
    const reportedUserId = document.getElementById('reportedUserId');
    const reportedUserType = document.getElementById('reportedUserType');
    
    if (reportedUserId) reportedUserId.value = userId || '';
    if (reportedUserType) reportedUserType.value = userType || '';
    
    // Clear previous form data
    if (reportForm) {
      reportForm.reset();
      const errorMsg = document.getElementById('reportError');
      if (errorMsg) {
        errorMsg.style.display = 'none';
        errorMsg.textContent = '';
      }
    }
    
    // Show the modal with animation
    reportModal.style.display = 'flex';
    // Trigger reflow to ensure the display property is applied
    void reportModal.offsetHeight;
    // Add active class for animation
    reportModal.classList.add('active');
    
    // Prevent body scroll
    document.body.style.overflow = 'hidden';
    
    // Focus the first interactive element for better accessibility
    const firstInput = reportModal.querySelector('input, select, textarea, button');
    if (firstInput) firstInput.focus();
  }
  
  // Function to hide the report modal with animation
  function hideReportModal() {
    if (!reportModal) return;
    
    // Remove active class for fade out animation
    reportModal.classList.remove('active');
    
    // Wait for animation to complete before hiding
    setTimeout(() => {
      reportModal.style.display = 'none';
      // Restore body scroll
      document.body.style.overflow = 'auto';
    }, 200); // Match this with your CSS transition duration
  }
  
  // Add click event to report button
  if (reportUserBtn) {
    reportUserBtn.addEventListener('click', (e) => {
      e.preventDefault();
      e.stopPropagation();
      
      // Close the menu if open
      if (chatMenuDropdown) chatMenuDropdown.classList.remove('active');
      
      // Get the current user being chatted with
      let reportedUserId = null;
      let reportedUserName = null;
      let reportedUserType = null;
      
      if (currentMode === 'seller' && currentSellerId) {
        reportedUserId = currentSellerId;
        reportedUserName = currentSellerName ? currentSellerName.textContent : 'Seller';
        reportedUserType = 'seller';
      } else if (currentMode === 'rider' && currentRiderId) {
        reportedUserId = currentRiderId;
        reportedUserName = currentSellerName ? currentSellerName.textContent : 'Rider';
        reportedUserType = 'rider';
      }
      
      // If no user is selected, show error in the modal
      if (!reportedUserId) {
        const errorMsg = document.getElementById('reportError');
        if (errorMsg) {
          errorMsg.textContent = 'Please select a conversation first';
          errorMsg.style.display = 'block';
          // Show the modal to display the error with empty user data
          showReportModal('', '', '');
        } else {
          alert('Please select a conversation first');
        }
        return;
      }
      
      // Show the report modal with user details
      showReportModal(reportedUserId, reportedUserName, reportedUserType);
      
      // Set up violation types
      const violationTypeSelect = document.getElementById('violationType');
      if (violationTypeSelect) {
        // Clear existing options except the first one
        while (violationTypeSelect.options.length > 1) {
          violationTypeSelect.remove(1);
        }
        
        // Add violation types based on user type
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
        
        const riderViolations = [
          'Rider delays delivery without valid reason',
          'Rider mishandles or damages the parcel',
          'Rider is rude or disrespectful',
          'Rider loses the parcel during delivery',
          'Rider refuses to deliver to the address',
          'Rider does not follow delivery instructions',
          'Rider falsely reports that the recipient is unavailable',
          'Rider attempts to open or tamper with the package',
          'Rider overcharges or asks for extra fees',
          'Rider marks delivery as complete without actual delivery'
        ];
        
        // Add the appropriate violations based on user type
        const violations = reportedUserType === 'seller' ? sellerViolations : riderViolations;
        violations.forEach(violation => {
          const option = new Option(violation, violation);
          violationTypeSelect.add(option);
        });
      }
      
      // Add event listener for form submission
      if (reportForm) {
        reportForm.onsubmit = async function(e) {
          e.preventDefault();
          
          const submitBtn = reportForm.querySelector('button[type="submit"]');
          const originalText = submitBtn ? submitBtn.innerHTML : '';
          
          try {
            if (submitBtn) {
              submitBtn.disabled = true;
              submitBtn.innerHTML = 'Submitting...';
            }
            
            // Read values by element IDs/named inputs (inputs may not have name attributes)
            const errorMsg = document.getElementById('reportError');
            const vType = (document.getElementById('violationType')?.value || '').trim();
            const desc = (document.getElementById('description')?.value || '').toString().trim();
            const reportedUserIdVal = document.getElementById('reportedUserId')?.value || '';
            const reportedUserTypeVal = document.getElementById('reportedUserType')?.value || '';
            if (!vType) {
              if (errorMsg) {
                errorMsg.textContent = 'Please select a violation type';
                errorMsg.style.display = 'block';
              }
              return;
            }
            if (!desc) {
              if (errorMsg) {
                errorMsg.textContent = 'Please provide a description';
                errorMsg.style.display = 'block';
              }
              return;
            }
            const reason = `${vType || 'Report'}: ${desc}`.trim();
            const context = (reportedUserTypeVal ? `type:${reportedUserTypeVal}` : '');
            const response = await fetch('/api/report-user', {
              method: 'POST',
              headers: {
                'Content-Type': 'application/json',
                'Accept': 'application/json',
              },
              credentials: 'same-origin',
              body: JSON.stringify({
                reported_user_id: Number(reportedUserIdVal),
                reason: reason,
                context: context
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
            
            if (response.ok && data && data.success) {
              const form = e.target;
              form.reset();

              // Close modal after delay
              setTimeout(() => {
                hideReportModal();
                // Show a top-right toast after saving
                if (typeof showSuccessMessage === 'function') {
                  showSuccessMessage();
                }
              }, 2000);
            } else {
              throw new Error((data && data.message) || `Failed to submit report (HTTP ${response.status})`);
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
            if (submitBtn) {
              submitBtn.disabled = false;
              submitBtn.innerHTML = originalText;
            }
          }
        };
      }
    });
  }

  function closeChatWindowUI() {
    const chatWindow = document.getElementById('chatWindow');
    if (chatWindow) {
      chatWindow.classList.remove('active');
      chatWindow.classList.remove('expanded');
    }
    // Hide backdrop
    hideChatBackdrop();
    // Also close the inquiry card if it exists
    const orderInquiryCard = document.getElementById('orderInquiryCard');
    if (orderInquiryCard) {
      orderInquiryCard.remove();
    }
    stopPolling();
    stopTimestampUpdates();
    if (threadsPollTimer) { clearInterval(threadsPollTimer); threadsPollTimer = null; }
    sessionStorage.removeItem('chatWindowOpen');
    sessionStorage.removeItem('lastSellerId');
    sessionStorage.removeItem('lastRiderId');
    if (chatMenuDropdown) chatMenuDropdown.classList.remove('active');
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
    }
  }

  // Close modal when clicking outside, pressing Escape, or clicking close buttons
  if (reportModal) {
    // Close when clicking outside the modal content
    reportModal.addEventListener('click', (e) => {
      if (e.target === reportModal) {
        hideReportModal();
      }
    });
    
    // Close when pressing Escape key
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && reportModal.classList.contains('active')) {
        hideReportModal();
      }
    });
    
    // Close when clicking the close button
    const closeButtons = document.querySelectorAll('.close-modal');
    closeButtons.forEach(button => {
      button.addEventListener('click', (e) => {
        e.preventDefault();
        hideReportModal();
      });
    });
  }
  
  // Show success message function
  function showSuccessMessage() {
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
      if (item.dataset.sellerId) {
        openConversation(item.dataset.sellerId);
        return;
      }
      const riderId = item.getAttribute('data-rider-id');
      if (riderId) {
        const orderId = item.getAttribute('data-order-id');
        openRiderConversation(riderId, orderId);
      }
    });
  }
  
  // Expose openRiderConversation globally for other scripts
  window.openRiderConversation = openRiderConversation;

  async function sendMessage() {
    if (!chatInput) return;
    const text = chatInput.value.trim();
    if (!text) return;

    console.log('[sendMessage] Mode:', currentMode, 'Seller:', currentSellerId, 'Rider:', currentRiderId);

    // Optimistic UI append
    const currentTime = new Date().toISOString();
    if (currentMode === 'seller') {
      if (!apiThreads[currentSellerId]) apiThreads[currentSellerId] = [];
      apiThreads[currentSellerId].push({ from: 'user', text, sender_name: 'Buyer', sender_role: 'buyer', ts: currentTime });
      renderMessages(currentSellerId);
    } else if (currentMode === 'rider') {
      if (!apiThreadsRider[currentRiderId]) apiThreadsRider[currentRiderId] = [];
      apiThreadsRider[currentRiderId].push({ from: 'buyer', text, sender_name: 'Buyer', sender_role: 'buyer', ts: currentTime });
      renderRiderMessages(currentRiderId);
    }
    
    chatInput.value = '';
    
    // Immediately remove unread badge from conversation item
    let conversationItem = null;
    if (currentMode === 'seller' && currentSellerId) {
      conversationItem = conversationList.querySelector(`[data-seller-id='${currentSellerId}']`);
    } else if (currentMode === 'rider' && currentRiderId) {
      conversationItem = conversationList.querySelector(`[data-rider-id='${currentRiderId}']`);
    }
    
    if (conversationItem) {
      conversationItem.classList.remove('unread');
      conversationItem.dataset.unread = 'false';
      const badge = conversationItem.querySelector('.convo-unread-badge');
      if (badge) badge.style.display = 'none';
      updateMessageBadge();
    }
    
    // Send to server
    try {
      let url, body;
      if (currentMode === 'seller') {
        url = '/chat/send';
        body = new URLSearchParams({ seller_id: currentSellerId, text });
      } else if (currentMode === 'rider') {
        url = '/buyer/rider_chat/send';
        // Use order_id if available (backend will find rider), otherwise use rider_id
        if (currentRiderOrderId) {
          body = new URLSearchParams({ order_id: currentRiderOrderId, text });
        } else {
          body = new URLSearchParams({ rider_id: currentRiderId, text });
        }
      }
      if (url && body) {
        console.log('[sendMessage] Sending to:', url, 'Body:', body.toString());
        const res = await fetch(url, {
          method: 'POST',
          credentials: 'same-origin',
          cache: 'no-store',
          body: body
        });
        
        if (!res.ok) {
          console.error('[sendMessage] HTTP Error:', res.status, res.statusText);
          alert('Failed to send message: HTTP ' + res.status);
          return;
        }
        
        const data = await res.json().catch(() => ({}));
        console.log('[sendMessage] Response:', data);
        
        if (data.ok === false) {
          console.error('[sendMessage] Failed:', data);
          let errorMsg = 'Failed to send message.';
          if (data.error === 'no_rider_assigned') {
            errorMsg = 'No rider has been assigned to this order yet. Please assign a rider first.';
          } else if (data.error === 'conversation_creation_failed') {
            errorMsg = 'Could not create conversation with rider. Please try again.';
          } else if (data && data.error) {
            errorMsg = `Failed to send: ${data.error}`;
          }
          alert(errorMsg);
          return;
        }
        
        // Reload the thread to show the sent message from server
        if (currentMode === 'rider') {
          console.log('[sendMessage] Reloading rider thread:', currentRiderId);
          await loadRiderThread(currentRiderId);
        } else if (currentMode === 'seller') {
          await loadThread(currentSellerId);
        }
        
        // Trigger realtime message count update
        if (typeof window.updateMessageCountNow === 'function') {
          setTimeout(() => {
            window.updateMessageCountNow();
          }, 500);
        }
      }
    } catch (e) {
      console.error('[sendMessage] Error:', e);
      alert('Error sending message: ' + e.message);
    }
  }

  if (chatSend) chatSend.addEventListener('click', sendMessage);
  if (chatInput) {
    chatInput.addEventListener('keypress', (e) => {
      if (e.key === 'Enter') { e.preventDefault(); sendMessage(); }
    });
  }
  
  // Close modal when clicking outside
  if (reportModal) {
    window.addEventListener('click', (e) => {
      if (e.target === reportModal) {
        reportModal.style.display = 'none';
        document.body.style.overflow = 'auto';
      }
    });
    
    // Close modal with Escape key
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && reportModal.style.display === 'flex') {
        reportModal.style.display = 'none';
        document.body.style.overflow = 'auto';
      }
    });
    
    // Handle close button click
    const closeButtons = document.querySelectorAll('.close-modal');
    closeButtons.forEach(button => {
      button.addEventListener('click', () => {
        reportModal.style.display = 'none';
        document.body.style.overflow = 'auto';
      });
    });
  }
  
  // (Report form submission is handled when opening the modal to avoid duplicate bindings.)

  if (chatSearch) {
    chatSearch.addEventListener('input', (e) => {
      const searchTerm = e.target.value.toLowerCase();
      const items = conversationList.querySelectorAll('.conversation-item');
      items.forEach(item => {
        const name = (item.dataset.sellerName || item.getAttribute('data-rider-name') || '').toLowerCase();
        if (name.includes(searchTerm)) {
          item.style.display = 'flex';
        } else {
          item.style.display = 'none';
        }
      });
    });
  }

  // Chat Seller from product detail
  const chatSellerBtn = document.getElementById('chatSellerBtn');
  if (chatSellerBtn) {
    chatSellerBtn.addEventListener('click', async (e) => {
      e.preventDefault();
      const chatWindow = document.getElementById('chatWindow');
      if (!chatWindow || !conversationList) return;

      const btnSellerId = chatSellerBtn.getAttribute('data-seller-id');
      const btnSellerName = chatSellerBtn.getAttribute('data-seller-name');
      const ctx = (window.PRODUCT_SELLER || {});
      const sellerId = String(ctx.seller_id || btnSellerId || '').trim();
      const sellerName = String(ctx.seller_name || btnSellerName || 'Seller').trim();
        if (!sellerId) {
        chatWindow.classList.add('active');
        chatWindow.classList.add('expanded');
        showChatBackdrop();
        return;
      }

      // Ensure server-side conversation exists and load messages
      await loadThread(sellerId); // backend will create if missing
      // Refresh conversation list to include this seller if new
      await fetchBuyerThreadsIfAny();
      // Open the seller conversation (continues the same thread)
      const item = conversationList.querySelector(`[data-seller-id='${sellerId}']`);
      if (!item) {
        // Fallback: create a minimal UI item without seeding fake messages
        const el = document.createElement('div');
        el.className = 'conversation-item';
        el.setAttribute('data-seller-id', sellerId);
        el.setAttribute('data-seller-name', sellerName);
        const initial = (sellerName || 'S').substring(0,1).toUpperCase();
        el.innerHTML = `
          <div class="convo-avatar">${initial}</div>
          <div class="convo-details">
            <h4 class="convo-title">${sellerName}</h4>
            <p class="convo-snippet">Tap to open</p>
          </div>
        `;
        conversationList.prepend(el);
      }
      openConversation(sellerId);
      chatWindow.classList.add('active');
      chatWindow.classList.add('expanded');
      showChatBackdrop();
    });
  }

  // Auto-load seller conversation if context is present (product page)
  (async function autoLoadFromContext() {
    const ctx = (window.PRODUCT_SELLER || {});
    if (!ctx || !ctx.seller_id) return;
    if (!conversationList) return;
    const sellerId = String(ctx.seller_id);
    const sellerName = String(ctx.seller_name || 'Seller');
    
    // Remember seller context
    currentSellerId = sellerId;
    
    // Pre-load messages for this seller (so they appear after refresh)
    await loadThread(sellerId);
    
    // Check if chat window was open before (using sessionStorage)
    const wasOpen = sessionStorage.getItem('chatWindowOpen') === 'true';
    const lastSellerId = sessionStorage.getItem('lastSellerId');
    
    if (wasOpen && lastSellerId === sellerId) {
      // Restore chat window state
      const chatWindow = document.getElementById('chatWindow');
      if (chatWindow) {
        await fetchBuyerThreadsIfAny();
        // Wait a bit for conversation list to populate
        setTimeout(() => {
          const item = conversationList.querySelector(`[data-seller-id='${sellerId}']`);
          if (item) {
            openConversation(sellerId);
            chatWindow.classList.add('active');
            chatWindow.classList.add('expanded');
            showChatBackdrop();
          }
        }, 100);
      }
    }
  })();

  // Real-time timestamp updates (update displayed timestamps every minute)
  let timestampUpdateInterval = null;
  function startTimestampUpdates() {
    if (timestampUpdateInterval) clearInterval(timestampUpdateInterval);
    timestampUpdateInterval = setInterval(() => {
      if (currentMode === 'seller' && currentSellerId) {
        renderMessages(currentSellerId);
      } else if (currentMode === 'rider' && currentRiderId) {
        renderRiderMessages(currentRiderId);
      }
    }, 60000); // Update every minute
  }
  
  function stopTimestampUpdates() {
    if (timestampUpdateInterval) {
      clearInterval(timestampUpdateInterval);
      timestampUpdateInterval = null;
    }
  }

  // Function to update badge from localStorage
  function updateBadgeFromStorage() {
    const badge = document.getElementById('message-count');
    if (!badge) return;
    
    const data = localStorage.getItem('message_count_updated');
    if (data) {
      try {
        const parsed = JSON.parse(data);
        if (parsed.count > 0) {
          badge.textContent = parsed.count;
          badge.style.display = 'block';
        } else {
          badge.style.display = 'none';
        }
      } catch (err) {
        console.error('Error parsing badge count from storage:', err);
      }
    }
  }
  
  // Initialize badge from localStorage on page load
  updateBadgeFromStorage();
  
  // Initial fetch for home/chat pages
  fetchBuyerThreadsIfAny();
  
  // Also refresh when user opens chat via any .chat-trigger on buyer pages
  const chatTriggersOpen = chatTriggers || document.querySelectorAll('.chat-trigger');
  chatTriggersOpen.forEach(t => t.addEventListener('click', () => {
    setTimeout(() => { fetchBuyerThreadsIfAny(); }, 50);
  }));
  
  // Listen for storage changes from other tabs/windows
  window.addEventListener('storage', function(e) {
    if (e.key === 'message_count_updated') {
      updateBadgeFromStorage();
    }
  });
  
  // Listen for BroadcastChannel messages from other tabs
  if (typeof BroadcastChannel !== 'undefined') {
    try {
      const channel = new BroadcastChannel('message_count');
      channel.onmessage = function(event) {
        const badge = document.getElementById('message-count');
        if (badge) {
          if (event.data.count > 0) {
            badge.textContent = event.data.count;
            badge.style.display = 'block';
          } else {
            badge.style.display = 'none';
          }
        }
      };
    } catch (e) {
      console.error('BroadcastChannel setup error:', e);
    }
  }
  
  // Periodic check every 2 seconds to ensure badge is in sync
  setInterval(updateBadgeFromStorage, 2000);
  
  // Watch for changes in conversation list and update badge
  if (conversationList) {
    const observer = new MutationObserver(() => {
      updateBadgeFromStorage();
    });
    observer.observe(conversationList, { 
      childList: true, 
      subtree: true, 
      attributes: true, 
      attributeFilter: ['class'] 
    });
  }
});
