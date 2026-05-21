document.addEventListener('DOMContentLoaded', async function () {
  const container = document.getElementById('completed-orders');
  if (!container) return;

  // Modal elements
  const modal = document.getElementById('orderModal');
  const modalBody = document.getElementById('orderModalBody');
  const modalFooter = document.getElementById('orderModalFooter');
  const modalClose = document.getElementById('orderModalClose');
  const modalBackdrop = document.getElementById('orderModalBackdrop');

  const openModal = () => {
    if (!modal) return;
    modal.setAttribute('aria-hidden', 'false');
    modal.classList.add('active');
  };
  const closeModal = () => {
    if (!modal) return;
    modal.setAttribute('aria-hidden', 'true');
    modal.classList.remove('active');
    if (modalBody) modalBody.innerHTML = '';
    if (modalFooter) modalFooter.innerHTML = '';
  };
  if (modalClose) modalClose.addEventListener('click', closeModal);
  if (modalBackdrop) modalBackdrop.addEventListener('click', closeModal);

  const renderEmpty = (msg = 'No completed orders yet.') => {
    container.innerHTML = `<div class="order-empty">${msg}</div>`;
  };

  async function fetchCompleted() {
    try {
      const res = await fetch('/api/buyer/orders/completed');
      if (!res.ok) {
        renderEmpty('Failed to load orders.');
        return;
      }
      const data = await res.json();
      if (!Array.isArray(data) || data.length === 0) {
        renderEmpty();
        return;
      }

      const toPeso = (n) => `₱${Number(n || 0).toFixed(2)}`;

      const html = data.map(order => {
        // If order has multiple sellers, create separate order cards for each
        const sellers = [];
        const itemsBySeller = {};

        // Group items by seller
        (order.items || []).forEach(it => {
          const sellerId = it.seller_id || 0;
          const sellerName = it.seller_name || 'Unknown Seller';
          if (!itemsBySeller[sellerId]) {
            itemsBySeller[sellerId] = { name: sellerName, items: [], order_id: `${order.order_id}_${sellerId}` };
          }
          itemsBySeller[sellerId].items.push(it);
        });

        // Create separate order cards for each seller
        Object.values(itemsBySeller).forEach(seller => {
          // Get seller ID from first item
          const currentSellerId = seller.items[0]?.seller_id || 0;
          
          // Calculate seller-specific totals
          const sellerSubtotal = seller.items.reduce((sum, item) => sum + (item.price * item.qty), 0);
          const sellerShipping = 50; // ₱50 per seller
          const sellerDiscount = 0; // Individual seller discount (if applicable)
          const sellerTotal = sellerSubtotal + sellerShipping - sellerDiscount;

          const sellerItems = seller.items.map(it => {
            const r = Number(it.review_rating || 0);
            const stars = r > 0 ? Array.from({length:5}, (_,i)=>`<span style="color:${i<r?'#f5a623':'#666'};font-size:14px;">★</span>`).join('') : '';
            const comment = it.review_comment ? `<div class="oi-review-comment" style="font-size:13px;color:#ffffff;margin-top:6px;white-space:pre-wrap;padding:4px 0;">${it.review_comment}</div>` : '';
            const reviewBlock = r ? `<div class="oi-review" style="margin-top:4px;display:flex;align-items:center;gap:6px;">
                <div class="oi-review-stars">${stars}</div>
              </div>${comment}` : '';
            return `
            <a href="/product/${it.product_id}" style="text-decoration: none; color: inherit; display: block;">
              <div class="oi-item" style="cursor: pointer;">
                <div class="oi-thumb"><img src="${it.image_url || ''}" alt="${(it.product_name || '').replace(/"/g, '&quot;')}"/></div>
                <div class="oi-info">
                  <div class="oi-name">${it.product_name || ''}</div>
                  <div class="oi-meta">Qty: ${it.qty} • Price: ${toPeso(it.price)}</div>
                  ${reviewBlock}
                </div>
              </div>
            </a>`;
          }).join('');

          // Check if all items have been rated
          const allItemsRated = seller.items.every(it => Number(it.review_rating || 0) > 0);

          // Completed status
          let actionButtons = `<button type="button" class="btn-view" data-view-order="${seller.order_id}">View Details</button>`;
          actionButtons += ` <button type="button" class="btn-chat-seller" data-seller-id="${currentSellerId}" title="Chat with Seller"><i class="bi bi-chat-dots"></i></button>`;
          actionButtons += ` <button type="button" class="btn-chat-rider" data-order-id="${seller.order_id}" title="Chat with Rider"><i class="bi bi-bicycle"></i></button>`;
          // Only show Rate button if not all items have been rated
          if (!allItemsRated) {
            actionButtons += ` <button type="button" class="btn-rate-order" data-rate-order="${seller.order_id}">Rate</button>`;
          }

          sellers.push(`
            <section class="order-card" data-order-id="${seller.order_id}">
              <header class="order-head">
                <div class="oh-left">
                  <div class="oh-code">Order No: <strong>${seller.order_id}</strong></div>
                  <div class="oh-seller">Seller: <strong>${seller.name}</strong></div>
                </div>
                <div class="oh-right">
                  <span class="oh-status">Completed</span>
                  <span class="oh-total">Total: <strong>${toPeso(sellerTotal)}</strong></span>
                </div>
              </header>
              <div class="order-items">
                ${sellerItems}
              </div>
              <div class="order-actions">
                ${actionButtons}
              </div>
            </section>
          `);
        });

        return sellers.join('');
      }).flat().join('');

      container.innerHTML = html;
    } catch (e) {
      renderEmpty('Error loading orders.');
    }
  }

  async function showOrderDetails(orderId) {
    if (!modalBody || !modalFooter) return;
    modalBody.innerHTML = '<div class="loading">Loading…</div>';
    modalFooter.innerHTML = '';
    openModal();

    try {
      // Extract original order ID and seller ID from composite order ID
      const [originalOrderId, sellerId] = orderId.split('_');
      const res = await fetch(`/api/buyer/orders/details?order_id=${encodeURIComponent(originalOrderId)}&seller_id=${encodeURIComponent(sellerId || '')}`);
      const data = await res.json();
      if (!res.ok || data.error) {
        modalBody.innerHTML = `<div class="error">${data.error || 'Failed to load order details.'}</div>`;
        return;
      }

      const toPeso = (n) => `₱${Number(n || 0).toFixed(2)}`;

      // Filter items for this specific seller
      const sellerItems = (data.items || []).filter(it => String(it.seller_id || 0) === sellerId);

      // Calculate seller-specific totals
      const sellerSubtotal = sellerItems.reduce((sum, item) => sum + (item.price * item.qty), 0);
      const sellerShipping = 50; // ₱50 per seller
      const sellerDiscount = 0; // Individual seller discount (if applicable)
      const sellerTotal = sellerSubtotal + sellerShipping - sellerDiscount;

      const items = sellerItems.map(it => {
        const hasProof = it.proof_of_delivery_url && it.proof_of_delivery_url.trim() !== '';
        return `
        <div class="mdi-item" style="margin-bottom: ${hasProof ? '16px' : '0'};">
          <div class="mdi-thumb"><img src="${it.image_url || ''}" alt="${(it.product_name || '').replace(/"/g, '&quot;')}"/></div>
          <div class="mdi-info">
            <div class="mdi-name">${it.product_name}</div>
            <div class="mdi-meta">Qty: ${it.qty} • Price: ${toPeso(it.price)}</div>
            ${it.variant ? `<div class="mdi-variant">Variant: ${it.variant}</div>` : ''}
            ${hasProof ? `
            <div style="margin-top:12px;padding-top:12px;border-top:1px solid #e5e7eb;">
              <div style="font-weight:600;color:#111;margin-bottom:8px;font-size:13px;">Proof of Delivery</div>
              <div style="display:flex;gap:12px;align-items:center;">
                <img src="${it.proof_of_delivery_url}" alt="Proof of Delivery" style="width:100px;height:100px;object-fit:cover;border-radius:8px;border:1px solid #e5e7eb;cursor:pointer;" onclick="window.open('${it.proof_of_delivery_url}', '_blank')">
                <div style="flex:1;">
                  <div style="font-size:11px;color:#059669;margin-bottom:4px;"><i class="bi bi-check-circle-fill"></i> Proof uploaded</div>
                  <div style="font-size:10px;color:#6b7280;">Click to view full size</div>
                </div>
              </div>
            </div>
            ` : ''}
          </div>
        </div>
      `;
      }).join('');

      // Find seller name for this specific seller
      const sellerName = sellerItems.length > 0 ? sellerItems[0].seller_name || 'Unknown Seller' : 'Unknown Seller';

      modalBody.innerHTML = `
        <div class="mdi-head">
          <div><strong>Order No:</strong> ${orderId}</div>
          <div><strong>Seller:</strong> ${sellerName}</div>
          <div><strong>Status:</strong> Completed</div>
        </div>
        <div class="mdi-shipping">
          <div><strong>Name:</strong> ${data.full_name || ''}</div>
          <div><strong>Email:</strong> ${data.email || ''}</div>
          <div><strong>Phone:</strong> ${data.phone || ''}</div>
          <div><strong>Address:</strong> ${data.address || ''}</div>
          <div><strong>Order Date:</strong> ${data.created_at ? new Date(data.created_at).toLocaleString() : ''}</div>
        </div>
        <div class="mdi-items">${items}</div>
        <div class="mdi-summary">
          <div><span>Subtotal</span><span>${toPeso(sellerSubtotal)}</span></div>
          <div><span>Shipping</span><span>${toPeso(sellerShipping)}</span></div>
          <div class="mdi-total"><span>Total</span><span>${toPeso(sellerTotal)}</span></div>
        </div>
      `;
    } catch (e) {
      modalBody.innerHTML = '<div class="error">Error loading order details.</div>';
    }
  }

  container.addEventListener('click', async (e) => {
    console.log('Click detected on:', e.target);
    console.log('Closest btn-chat-seller:', e.target.closest('.btn-chat-seller'));
    
    // Chat with Seller button - check first to prevent other handlers
    const chatSellerBtn = e.target.closest('.btn-chat-seller');
    if (chatSellerBtn) {
      console.log('Chat seller button clicked! Seller ID:', chatSellerBtn.getAttribute('data-seller-id'));
      e.preventDefault();
      e.stopPropagation();
      const sellerId = chatSellerBtn.getAttribute('data-seller-id');
      // Get order ID from the parent order card
      const orderCard = chatSellerBtn.closest('.order-card');
      const orderId = orderCard ? orderCard.getAttribute('data-order-id') : null;
      if (sellerId) {
        console.log('Opening chat with seller:', sellerId, 'for order:', orderId);
        await openChatWithSeller(sellerId, orderId);
      }
      return;
    }
    
    // Chat with Rider button
    const chatRiderBtn = e.target.closest('.btn-chat-rider');
    if (chatRiderBtn) {
      console.log('Chat rider button clicked!');
      e.preventDefault();
      e.stopPropagation();
      const orderId = chatRiderBtn.getAttribute('data-order-id');
      if (orderId) {
        await openChatWithRider(orderId);
      }
      return;
    }
    
    const btn = e.target.closest('[data-view-order]');
    if (btn) {
      const orderId = btn.getAttribute('data-view-order');
      if (orderId) showOrderDetails(orderId);
    }
    const rateBtn = e.target.closest('[data-rate-order]');
    if (rateBtn) {
      const orderId = rateBtn.getAttribute('data-rate-order');
      if (orderId) openReviewForm(orderId);
    }
  });

  // Function to open chat with seller
  async function openChatWithSeller(sellerId, orderId) {
    const chatWindow = document.getElementById('chatWindow');
    const conversationList = document.getElementById('conversationList');
    if (!chatWindow || !conversationList) return;

    // Get order details to create visual order card
    let orderCardHtml = '';
    if (orderId) {
      try {
        const [originalOrderId, sellerIdFromOrder] = orderId.split('_');
        const detailsRes = await fetch(`/api/buyer/orders/details?order_id=${encodeURIComponent(originalOrderId)}&seller_id=${encodeURIComponent(sellerIdFromOrder || '')}`, { credentials: 'same-origin', cache: 'no-store' });
        if (detailsRes.ok) {
          const orderData = await detailsRes.json().catch(() => null);
          if (orderData && !orderData.error) {
            const sellerItems = (orderData.items || []).filter(it => String(it.seller_id || 0) === sellerIdFromOrder);
            const toPeso = (n) => `₱${Number(n || 0).toFixed(2)}`;
            const subtotal = sellerItems.reduce((sum, item) => sum + (item.price * item.qty), 0);
            const shipping = 50;
            const total = subtotal + shipping;
            const itemCount = sellerItems.reduce((sum, item) => sum + item.qty, 0);
            const firstItem = sellerItems[0] || {};
            const productName = firstItem.product_name || 'Product';
            const productImage = firstItem.image_url || '';
            
            orderCardHtml = `
              <div style="background: #f8f9fa; border: 1px solid #e0e0e0; border-radius: 12px; padding: 16px; margin: 8px 0; max-width: 400px;">
                <div style="font-weight: 600; font-size: 15px; margin-bottom: 12px; color: #333;">You are inquiring about this order</div>
                <div style="display: flex; gap: 12px; margin-bottom: 12px;">
                  <img src="${productImage}" style="width: 80px; height: 80px; object-fit: cover; border-radius: 8px; border: 1px solid #ddd;" />
                  <div style="flex: 1;">
                    <div style="font-size: 14px; color: #555; margin-bottom: 4px;">${productName}</div>
                    <div style="font-size: 13px; color: #666;">${itemCount} Item${itemCount > 1 ? 's' : ''}, Total: ${toPeso(total)}</div>
                    <div style="font-size: 13px; color: #27ae60; font-weight: 600; margin-top: 4px;">Completed</div>
                  </div>
                </div>
                <div style="font-size: 13px; color: #666; display: flex; align-items: center; gap: 8px;">
                  <span>Order ID</span>
                  <span style="color: #333; font-weight: 500;">${orderId}</span>
                  <button onclick="navigator.clipboard.writeText('${orderId}')" style="background: none; border: 1px solid #ddd; padding: 2px 6px; border-radius: 4px; cursor: pointer; font-size: 11px;">📋</button>
                </div>
              </div>
            `;
          }
        }
      } catch (e) {
        console.error('Error fetching order details:', e);
      }
    }

    // Let message_buyer.js handle conversation loading

    // Find and click the seller conversation item
    setTimeout(() => {
      const sellerItem = conversationList.querySelector(`[data-seller-id='${sellerId}']`);
      if (sellerItem) {
        sellerItem.click();
      }
      chatWindow.classList.add('active');
      
      // Show floating order card with X button and "Ask about Order" button
      if (orderCardHtml) {
        setTimeout(async () => {
          try {
            const [originalOrderId, sellerIdFromOrder] = orderId.split('_');
            const detailsRes = await fetch(`/api/buyer/orders/details?order_id=${encodeURIComponent(originalOrderId)}&seller_id=${encodeURIComponent(sellerIdFromOrder || '')}`, { credentials: 'same-origin', cache: 'no-store' });
            
            if (detailsRes.ok) {
              const orderData = await detailsRes.json().catch(() => null);
              if (orderData && !orderData.error) {
                const sellerItems = (orderData.items || []).filter(it => String(it.seller_id || 0) === sellerIdFromOrder);
                const toPeso = (n) => `₱${Number(n || 0).toFixed(2)}`;
                const subtotal = sellerItems.reduce((sum, item) => sum + (item.price * item.qty), 0);
                const shipping = 50;
                const total = subtotal + shipping;
                const itemCount = sellerItems.reduce((sum, item) => sum + item.qty, 0);
                const firstItem = sellerItems[0] || {};
                const productName = firstItem.product_name || 'Product';
                const productImage = firstItem.image_url || '';
                
                // Create floating card
                const floatingCard = document.createElement('div');
                floatingCard.id = 'orderInquiryCard';
                floatingCard.style.cssText = 'position: fixed; bottom: 100px; right: 20px; background: white; border-radius: 16px; box-shadow: 0 4px 12px rgba(0,0,0,0.15); padding: 20px; max-width: 350px; z-index: 10000; animation: slideIn 0.3s ease-out;';
                floatingCard.innerHTML = `
                  <style>
                    @keyframes slideIn {
                      from { transform: translateY(20px); opacity: 0; }
                      to { transform: translateY(0); opacity: 1; }
                    }
                  </style>
                  <button id="closeOrderCard" style="position: absolute; top: 10px; right: 10px; background: none; border: none; font-size: 24px; color: #999; cursor: pointer; padding: 0; width: 30px; height: 30px; line-height: 1;">×</button>
                  <div style="margin-bottom: 16px;">
                    <div style="display: flex; gap: 12px; align-items: center; margin-bottom: 12px;">
                      <img src="${productImage}" style="width: 60px; height: 60px; object-fit: cover; border-radius: 8px; border: 1px solid #ddd;" />
                      <div style="flex: 1;">
                        <div style="font-size: 14px; font-weight: 600; color: #333; margin-bottom: 4px;">${productName}</div>
                        <div style="font-size: 12px; color: #666;">${itemCount} Item${itemCount > 1 ? 's' : ''}</div>
                        <div style="font-size: 13px; color: #27ae60; font-weight: 600; margin-top: 2px;">Completed</div>
                      </div>
                    </div>
                    <div style="font-size: 12px; color: #666; margin-bottom: 8px;">
                      <span>Order #${orderId}</span> • <span style="font-weight: 600; color: #333;">${toPeso(total)}</span>
                    </div>
                  </div>
                  <button id="askAboutOrderBtn" style="width: 100%; background: #ff6b35; color: white; border: none; padding: 12px; border-radius: 8px; font-size: 14px; font-weight: 600; cursor: pointer; box-shadow: 0 2px 4px rgba(255,107,53,0.3);">
                    Ask about Order
                  </button>
                `;
                
                document.body.appendChild(floatingCard);
                
                // Store product ID for click handler
                const productId = firstItem.product_id;
                
                // Make card clickable to redirect to product details
                floatingCard.style.cursor = 'pointer';
                floatingCard.addEventListener('click', (e) => {
                  // Don't redirect if clicking close button or ask button
                  if (e.target.id === 'closeOrderCard' || e.target.id === 'askAboutOrderBtn' || e.target.closest('#askAboutOrderBtn')) {
                    return;
                  }
                  window.location.href = `/product/${productId}`;
                });
                
                // Close button handler
                document.getElementById('closeOrderCard').addEventListener('click', (e) => {
                  e.stopPropagation();
                  floatingCard.remove();
                });
                
                // Ask button handler
                document.getElementById('askAboutOrderBtn').addEventListener('click', async () => {
                  floatingCard.remove();
                  
                  // Send order card to chat
                  const chatBody = document.getElementById('chatBody');
                  if (chatBody) {
                    // Don't display order card in chat - it's shown as floating card instead
                    // const orderMsgEl = document.createElement('div');
                    // orderMsgEl.className = 'chat-message user';
                    // orderMsgEl.innerHTML = `<div class="message-content">${orderCardHtml}</div>`;
                    // chatBody.appendChild(orderMsgEl);
                    // chatBody.scrollTop = chatBody.scrollHeight;
                    
                    // Send both messages in parallel
                    try {
                      const form = new URLSearchParams();
                      form.set('seller_id', String(sellerId));
                      form.set('text', orderCardHtml);
                      
                      const followUpForm = new URLSearchParams();
                      followUpForm.set('seller_id', String(sellerId));
                      followUpForm.set('text', 'I have a question about this order');
                      
                      // Send both messages at the same time
                      await Promise.all([
                        fetch('/chat/send', {
                          method: 'POST',
                          credentials: 'same-origin',
                          cache: 'no-store',
                          body: form
                        }),
                        fetch('/chat/send', {
                          method: 'POST',
                          credentials: 'same-origin',
                          cache: 'no-store',
                          body: followUpForm
                        })
                      ]);
                    } catch (e) {
                      console.error('Error sending messages:', e);
                    }
                  }
                });
              }
            }
          } catch (e) {
            console.error('Error preparing seller inquiry:', e);
          }
        }, 400);
      }
    }, 100);
  }

  // Function to open chat with rider
  async function openChatWithRider(orderId) {
    try {
      const chatWindow = document.getElementById('chatWindow');
      const conversationList = document.getElementById('conversationList');
      if (!chatWindow || !conversationList) return;

      // Extract original numeric order id (cards use composite like "<orderId>_<sellerId>")
      const originalOrderId = String(orderId || '').split('_')[0];
      if (!originalOrderId || !/^\d+$/.test(originalOrderId)) {
        console.warn('[openChatWithRider] invalid order id:', orderId);
        return;
      }

      // Get rider_id from the order by calling the thread endpoint (creates conversation if needed)
      const threadRes = await fetch(`/buyer/rider_chat/thread?order_id=${encodeURIComponent(originalOrderId)}`, { credentials: 'same-origin', cache: 'no-store' });
      if (!threadRes.ok) return;
      const threadData = await threadRes.json().catch(() => null);
      if (!threadData || !threadData.ok || !threadData.rider || !threadData.rider.id) {
        console.warn('[openChatWithRider] no rider found for order:', originalOrderId);
        return;
      }
      const riderId = String(threadData.rider.id);

      // Let message_buyer.js handle conversation loading

      // Find and click the rider conversation item by rider_id
      setTimeout(() => {
        const item = conversationList.querySelector(`[data-rider-id='${riderId}']`);
        if (item) {
          // Trigger openRiderConversation with both riderId and orderId
          if (window.openRiderConversation) {
            window.openRiderConversation(riderId, originalOrderId);
          } else {
            item.click();
          }
        }
        chatWindow.classList.add('active');
        chatWindow.classList.add('expanded');
        
        // Show floating order card with X button and "Ask about Order" button
        setTimeout(async () => {
          const chatWindow = document.getElementById('chatWindow');
          if (chatWindow && originalOrderId) {
            try {
              // Fetch order details
              const detailsRes = await fetch(`/api/buyer/orders/details?order_id=${encodeURIComponent(originalOrderId)}`, { credentials: 'same-origin', cache: 'no-store' });
              let orderCardHtml = '';
              
              if (detailsRes.ok) {
                const orderData = await detailsRes.json().catch(() => null);
                if (orderData && !orderData.error && orderData.items && orderData.items.length > 0) {
                  const items = orderData.items;
                  const toPeso = (n) => `₱${Number(n || 0).toFixed(2)}`;
                  const subtotal = items.reduce((sum, item) => sum + (item.price * item.qty), 0);
                  const shipping = 50;
                  const total = subtotal + shipping;
                  const itemCount = items.reduce((sum, item) => sum + item.qty, 0);
                  const firstItem = items[0] || {};
                  const productImage = firstItem.image_url || '';
                  const productName = firstItem.product_name || 'Product';
                  
                  // Get status
                  const itemStatuses = items.map(it => String(it.status || '').toLowerCase());
                  let displayStatus = 'Completed';
                  if (itemStatuses.every(s => s === 'delivered')) {
                    displayStatus = 'Delivered';
                  }
                  
                  const orderCardHtml = `
                    <div style="background: #f8f9fa; border: 1px solid #e0e0e0; border-radius: 12px; padding: 16px; margin: 8px 0; max-width: 400px;">
                      <div style="font-weight: 600; font-size: 15px; margin-bottom: 12px; color: #333;">You are inquiring about this order</div>
                      <div style="display: flex; gap: 12px; margin-bottom: 12px;">
                        <img src="${productImage}" style="width: 80px; height: 80px; object-fit: cover; border-radius: 8px; border: 1px solid #ddd;" />
                        <div style="flex: 1;">
                          <div style="font-size: 14px; color: #555; margin-bottom: 4px;">${productName}</div>
                          <div style="font-size: 13px; color: #666;">${itemCount} Item${itemCount > 1 ? 's' : ''}, Total: ${toPeso(total)}</div>
                          <div style="font-size: 13px; color: #27ae60; font-weight: 600; margin-top: 4px;">${displayStatus}</div>
                        </div>
                      </div>
                      <div style="font-size: 13px; color: #666; display: flex; align-items: center; gap: 8px;">
                        <span>Order ID</span>
                        <span style="color: #333; font-weight: 500;">${originalOrderId}</span>
                      </div>
                    </div>
                  `;
                  
                  // Create floating card
                  const floatingCard = document.createElement('div');
                  floatingCard.id = 'orderInquiryCard';
                  floatingCard.style.cssText = 'position: fixed; bottom: 100px; right: 20px; background: white; border-radius: 16px; box-shadow: 0 4px 12px rgba(0,0,0,0.15); padding: 20px; max-width: 350px; z-index: 10000; animation: slideIn 0.3s ease-out;';
                  floatingCard.innerHTML = `
                    <style>
                      @keyframes slideIn {
                        from { transform: translateY(20px); opacity: 0; }
                        to { transform: translateY(0); opacity: 1; }
                      }
                    </style>
                    <button id="closeOrderCard" style="position: absolute; top: 10px; right: 10px; background: none; border: none; font-size: 24px; color: #999; cursor: pointer; padding: 0; width: 30px; height: 30px; line-height: 1;">×</button>
                    <div style="margin-bottom: 16px;">
                      <div style="display: flex; gap: 12px; align-items: center; margin-bottom: 12px;">
                        <img src="${productImage}" style="width: 60px; height: 60px; object-fit: cover; border-radius: 8px; border: 1px solid #ddd;" />
                        <div style="flex: 1;">
                          <div style="font-size: 14px; font-weight: 600; color: #333; margin-bottom: 4px;">${productName}</div>
                          <div style="font-size: 12px; color: #666;">${itemCount} Item${itemCount > 1 ? 's' : ''}</div>
                          <div style="font-size: 13px; color: #27ae60; font-weight: 600; margin-top: 2px;">${displayStatus}</div>
                        </div>
                      </div>
                      <div style="font-size: 12px; color: #666; margin-bottom: 8px;">
                        <span>Order #${originalOrderId}</span> • <span style="font-weight: 600; color: #333;">${toPeso(total)}</span>
                      </div>
                    </div>
                    <button id="askAboutOrderBtn" style="width: 100%; background: #ff6b35; color: white; border: none; padding: 12px; border-radius: 8px; font-size: 14px; font-weight: 600; cursor: pointer; box-shadow: 0 2px 4px rgba(255,107,53,0.3);">
                      Ask about Order
                    </button>
                  `;
                  
                  document.body.appendChild(floatingCard);
                  
                  // Store product ID for click handler
                  const productId = items[0].product_id;
                  
                  // Make card clickable to redirect to product details
                  floatingCard.style.cursor = 'pointer';
                  floatingCard.addEventListener('click', (e) => {
                    // Don't redirect if clicking close button or ask button
                    if (e.target.id === 'closeOrderCard' || e.target.id === 'askAboutOrderBtn' || e.target.closest('#askAboutOrderBtn')) {
                      return;
                    }
                    window.location.href = `/product/${productId}`;
                  });
                  
                  // Close button handler
                  document.getElementById('closeOrderCard').addEventListener('click', (e) => {
                    e.stopPropagation();
                    floatingCard.remove();
                  });
                  
                  // Ask button handler
                  document.getElementById('askAboutOrderBtn').addEventListener('click', async () => {
                    floatingCard.remove();
                    
                    // Send both messages in parallel
                    const chatBody = document.getElementById('chatBody');
                    if (chatBody) {
                      // Don't display order card in chat - it's shown as floating card instead
                      // const orderMsgEl = document.createElement('div');
                      // orderMsgEl.className = 'chat-message user';
                      // orderMsgEl.innerHTML = `<div class="message-content">${orderCardHtml}</div>`;
                      // chatBody.appendChild(orderMsgEl);
                      // chatBody.scrollTop = chatBody.scrollHeight;
                      
                      // Send to server
                      try {
                        const form = new URLSearchParams();
                        form.set('order_id', String(originalOrderId));
                        form.set('text', orderCardHtml);
                        
                        const followUpForm = new URLSearchParams();
                        followUpForm.set('order_id', String(originalOrderId));
                        followUpForm.set('text', 'I have a question about this order');
                        
                        // Send both messages at the same time
                        await Promise.all([
                          fetch('/buyer/rider_chat/send', {
                            method: 'POST',
                            credentials: 'same-origin',
                            cache: 'no-store',
                            body: form
                          }),
                          fetch('/buyer/rider_chat/send', {
                            method: 'POST',
                            credentials: 'same-origin',
                            cache: 'no-store',
                            body: followUpForm
                          })
                        ]);
                      } catch (e) {
                        console.error('Error sending messages:', e);
                      }
                    }
                  });
                }
              }
            } catch (e) {
              console.error('Error preparing rider inquiry:', e);
            }
          }
        }, 400);
      }, 100);
    } catch (e) {
      console.error('[openChatWithRider] failed:', e);
    }
  }

  // Function to render stars for rating
  function renderStars(name, value = 0) {
    const stars = [1,2,3,4,5].map((s) => 
      `<label class="star" data-value="${s}" style="cursor:pointer;font-size:24px;color:${s <= value ? '#f5a623' : '#ddd'};user-select:none;">★</label>`
    ).join('');
    return `<div class="stars" data-name="${name}" data-value="${value}">${stars}</div>`;
  }

  // Function to update star UI
  function updateStarUI(group, val) {
    const stars = group.querySelectorAll('.star');
    stars.forEach(star => {
      const starValue = parseInt(star.getAttribute('data-value'));
      star.style.color = starValue <= val ? '#f5a623' : '#ddd';
      star.style.cursor = 'pointer';
      star.style.fontSize = '24px';
      star.style.marginRight = '2px';
    });
  }

  // Function to attach star click handlers
  function attachStarHandlers(container) {
    container.querySelectorAll('.stars').forEach(group => {
      group.addEventListener('click', (ev) => {
        const label = ev.target.closest('.star');
        if (!label) return;
        const val = parseInt(label.getAttribute('data-value'));
        group.setAttribute('data-value', val);
        updateStarUI(group, val);
      });
      const current = parseInt(group.getAttribute('data-value') || '0');
      updateStarUI(group, current);
    });
  }

  // Function to open review form
  async function openReviewForm(orderId) {
    try {
      const [originalOrderId, sellerId] = orderId.split('_');
      const res = await fetch(`/api/buyer/orders/details?order_id=${encodeURIComponent(originalOrderId)}&seller_id=${encodeURIComponent(sellerId || '')}`);
      const data = await res.json();
      if (!res.ok || data.error) {
        alert(data.error || 'Failed to open review form.');
        return;
      }

      const sellerItems = (data.items || []).filter(it => String(it.seller_id || 0) === String(sellerId));
      if (!sellerItems.length) {
        alert('No items to review for this seller.');
        return;
      }

      const toPeso = (n) => `₱${Number(n || 0).toFixed(2)}`;
      const formHtml = sellerItems.map(it => `
        <div class="review-item" data-product-id="${it.product_id}">
          <div class="ri-row">
            <img src="${it.image_url || ''}" alt="" style="width:56px;height:56px;object-fit:cover;border-radius:8px;border:1px solid #eee;margin-right:10px;"/>
            <div style="flex:1">
              <div style="font-weight:600;margin-bottom:4px;">${it.product_name || 'Product'}</div>
              ${renderStars(`rating_${it.product_id}`, 5)}
            </div>
          </div>
          <textarea class="ri-comment" placeholder="Write your feedback (optional)" style="width:100%;margin-top:8px;min-height:72px;border:1px solid #ddd;border-radius:8px;padding:8px;"></textarea>
        </div>
      `).join('');

      if (reviewModalBody) reviewModalBody.innerHTML = formHtml;
      if (reviewModalFooter) {
        reviewModalFooter.innerHTML = '';
        const skipBtn = document.createElement('button');
        skipBtn.textContent = 'Skip';
        skipBtn.className = 'btn-skip-review';
        skipBtn.addEventListener('click', async () => {
          closeReviewModal();
          await fetchCompleted();
        });
        const submitBtn = document.createElement('button');
        submitBtn.textContent = 'Submit Reviews';
        submitBtn.className = 'btn-submit-review';
        submitBtn.addEventListener('click', async () => submitReviews(orderId));
        reviewModalFooter.appendChild(skipBtn);
        reviewModalFooter.appendChild(submitBtn);
      }

      attachStarHandlers(reviewModalBody);
      openReviewModal();
    } catch (e) {
      alert('Error opening review form.');
    }
  }

  // Function to submit reviews
  async function submitReviews(orderId) {
    try {
      const [originalOrderId, sellerId] = orderId.split('_');
      const items = [];
      
      document.querySelectorAll('.review-item').forEach(item => {
        const productId = item.getAttribute('data-product-id');
        const starsGroup = item.querySelector('.stars');
        const rating = parseInt(starsGroup.getAttribute('data-value') || '0');
        const comment = item.querySelector('.ri-comment')?.value.trim() || '';
        
        if (productId && rating > 0) {
          items.push({ 
            product_id: parseInt(productId), 
            rating: rating, 
            comment: comment || null 
          });
        }
      });

      if (items.length === 0) {
        alert('Please rate at least one product.');
        return;
      }

      const res = await fetch('/api/reviews/submit', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          order_id: parseInt(originalOrderId), 
          seller_id: parseInt(sellerId), 
          items 
        })
      });
      
      const data = await res.json();
      if (!res.ok || !data.ok) {
        alert(data.error || 'Failed to submit reviews.');
        return;
      }
      
      alert('Reviews submitted successfully!');
      closeReviewModal();
      await fetchCompleted();
    } catch (e) {
      console.error('Error submitting reviews:', e);
      alert('Error submitting reviews. Please try again.');
    }
  }

  // Review modal elements
  const reviewModal = document.getElementById('reviewModal');
  const reviewModalBody = document.getElementById('reviewModalBody');
  const reviewModalFooter = document.getElementById('reviewModalFooter');
  const reviewModalClose = document.getElementById('reviewModalClose');
  const reviewModalBackdrop = document.getElementById('reviewModalBackdrop');

  const openReviewModal = () => {
    if (!reviewModal) return;
    reviewModal.setAttribute('aria-hidden', 'false');
    reviewModal.classList.add('active');
  };
  const closeReviewModal = () => {
    if (!reviewModal) return;
    reviewModal.setAttribute('aria-hidden', 'true');
    reviewModal.classList.remove('active');
    if (reviewModalBody) reviewModalBody.innerHTML = '';
    if (reviewModalFooter) reviewModalFooter.innerHTML = '';
  };
  if (reviewModalClose) reviewModalClose.addEventListener('click', closeReviewModal);
  if (reviewModalBackdrop) reviewModalBackdrop.addEventListener('click', closeReviewModal);

  // Initial load
  await fetchCompleted();
});
