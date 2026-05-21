document.addEventListener('DOMContentLoaded', async function () {
  const container = document.getElementById('ongoing-orders');
  if (!container) return;

  // Styled notification function
  function showNotification(message, type = 'success') {
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.innerHTML = `
      <div class="notification-content">
        <i class="bi bi-${type === 'success' ? 'check-circle-fill' : 'exclamation-circle-fill'}"></i>
        <span>${message}</span>
      </div>
    `;
    
    notification.style.cssText = `
      position: fixed;
      top: 50%;
      left: 50%;
      transform: translate(-50%, -50%);
      background: rgba(40, 40, 40, 0.95);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      border: 1px solid rgba(255, 255, 255, 0.3);
      color: #ffffff;
      padding: 20px 32px;
      border-radius: 12px;
      box-shadow: 0 8px 32px rgba(0, 0, 0, 0.4), inset 0 1px 1px rgba(255, 255, 255, 0.15);
      z-index: 10000;
      animation: slideInCenter 0.3s ease-out, slideOutCenter 0.3s ease-out 3.7s forwards;
      display: flex;
      align-items: center;
      gap: 12px;
      max-width: 400px;
      font-size: 14px;
      font-weight: 500;
    `;
    
    const icon = notification.querySelector('i');
    if (icon) {
      icon.style.cssText = 'font-size: 20px; flex-shrink: 0;';
    }
    
    document.body.appendChild(notification);
    
    setTimeout(() => {
      notification.remove();
    }, 4000);
  }

  // Modal elements
  const modal = document.getElementById('orderModal');
  const modalBody = document.getElementById('orderModalBody');
  const modalFooter = document.getElementById('orderModalFooter');
  const modalClose = document.getElementById('orderModalClose');
  const modalBackdrop = document.getElementById('orderModalBackdrop');

  // Review modal elements
  const reviewModal = document.getElementById('reviewModal');
  const reviewModalBody = document.getElementById('reviewModalBody');
  const reviewModalFooter = document.getElementById('reviewModalFooter');
  const reviewModalClose = document.getElementById('reviewModalClose');
  const reviewModalBackdrop = document.getElementById('reviewModalBackdrop');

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

  // Reusable confirmation modal helper (returns a Promise)
  function showConfirm(message, confirmText = 'Yes', cancelText = 'Cancel') {
    return new Promise((resolve) => {
      // If a confirm modal already exists, reuse it
      let confirmModal = document.getElementById('confirmModal');
      if (!confirmModal) {
        confirmModal = document.createElement('div');
        confirmModal.id = 'confirmModal';
        confirmModal.className = 'modal';
        confirmModal.innerHTML = `
          <div class="modal-dialog">
            <div class="modal-header">
              <h2 id="confirmModalTitle">Confirm</h2>
              <button class="modal-close" id="confirmModalClose" aria-label="Close">×</button>
            </div>
            <div class="modal-body" id="confirmModalBody"></div>
            <div class="modal-footer" id="confirmModalFooter"></div>
          </div>
          <div class="modal-backdrop" id="confirmModalBackdrop"></div>
        `;
        document.body.appendChild(confirmModal);

        // attach close handlers
        confirmModal.querySelector('#confirmModalClose').addEventListener('click', () => {
          confirmModal.setAttribute('aria-hidden', 'true');
          confirmModal.classList.remove('active');
          resolve(false);
        });
        confirmModal.querySelector('#confirmModalBackdrop').addEventListener('click', () => {
          confirmModal.setAttribute('aria-hidden', 'true');
          confirmModal.classList.remove('active');
          resolve(false);
        });
      }

      const body = confirmModal.querySelector('#confirmModalBody');
      const footer = confirmModal.querySelector('#confirmModalFooter');
      body.innerHTML = `<p style="margin:0; color: #ffffff;">${message}</p>`;
      footer.innerHTML = '';

      const btnCancel = document.createElement('button');
      btnCancel.className = 'btn-skip-review';
      btnCancel.textContent = cancelText;
      btnCancel.addEventListener('click', () => {
        confirmModal.setAttribute('aria-hidden', 'true');
        confirmModal.classList.remove('active');
        resolve(false);
      });

      const btnConfirm = document.createElement('button');
      btnConfirm.className = 'btn-confirm-order';
      btnConfirm.textContent = confirmText;
      btnConfirm.addEventListener('click', () => {
        confirmModal.setAttribute('aria-hidden', 'true');
        confirmModal.classList.remove('active');
        resolve(true);
      });

      footer.appendChild(btnCancel);
      footer.appendChild(btnConfirm);

      confirmModal.setAttribute('aria-hidden', 'false');
      confirmModal.classList.add('active');
    });
  }

  const renderEmpty = (msg = 'No orders yet.') => {
    container.innerHTML = `<div class="order-empty">${msg}</div>`;
  };

  async function fetchOngoing() {
    try {
      console.log('[buyer-ongoing] Fetching orders from API...');
      const res = await fetch('/api/buyer/orders/ongoing');
      console.log('[buyer-ongoing] API Response status:', res.status);
      
      if (!res.ok) {
        console.error('[buyer-ongoing] API returned error:', res.status);
        renderEmpty('Failed to load orders.');
        return;
      }
      
      const data = await res.json();
      console.log('[buyer-ongoing] API Response data:', data);
      console.log('[buyer-ongoing] Number of orders:', Array.isArray(data) ? data.length : 'not an array');
      
      if (Array.isArray(data) && data.length > 0) {
        console.log('[buyer-ongoing] First order:', data[0]);
        console.log('[buyer-ongoing] First order status:', data[0].status);
      }
      
      if (!Array.isArray(data) || data.length === 0) {
        renderEmpty();
        return;
      }

      const toPeso = (n) => `₱${Number(n || 0).toFixed(2)}`;

      const html = data.map(order => {
        // If order has multiple sellers, create separate order cards for each
        const sellers = [];
        const itemsBySeller = {};

        // Group items by seller, excluding items already completed
        (order.items || []).forEach(it => {
          const st = String(it.status || '').toLowerCase();
          if (st === 'completed') return; // don't show completed items in ongoing
          const sellerId = it.seller_id || 0;
          const sellerName = it.seller_name || 'Unknown Seller';
          if (!itemsBySeller[sellerId]) {
            itemsBySeller[sellerId] = { name: sellerName, items: [], order_id: `${order.order_id}_${sellerId}` };
          }
          itemsBySeller[sellerId].items.push(it);
        });

        // Create separate order cards for each seller
        Object.values(itemsBySeller).forEach(seller => {
          if (!seller.items || seller.items.length === 0) {
            return; // this seller already fully completed
          }
          
          // Use main order status directly from the order object
          // The order object has the status from the API response
          let sellerStatus = 'Pending';
          const orderStatus = String(order.status || '').toLowerCase();
          
          console.log('[buyer-ongoing] DEBUG - order object:', order);
          console.log('[buyer-ongoing] DEBUG - order.status:', order.status);
          console.log('[buyer-ongoing] DEBUG - orderStatus (lowercase):', orderStatus);
          
          // Map backend status to display status
          if (orderStatus === 'delivered') {
            sellerStatus = 'Delivered';
          } else if (orderStatus === 'in_transit' || orderStatus === 'picked-up') {
            sellerStatus = 'In Transit';
          } else if (orderStatus === 'accepted') {
            sellerStatus = 'Pick Up';
          } else if (orderStatus === 'ready') {
            sellerStatus = 'Packed';
          } else if (orderStatus === 'pending') {
            sellerStatus = 'Pending';
          }
          
          console.log('[buyer-ongoing] DEBUG - Final sellerStatus:', sellerStatus);
          
          // Get seller ID from first item
          const currentSellerId = seller.items[0]?.seller_id || 0;

          // Calculate seller-specific totals
          const sellerSubtotal = seller.items.reduce((sum, item) => sum + (item.price * item.qty), 0);
          const sellerShipping = 50; // ₱50 per seller
          const sellerDiscount = 0; // Individual seller discount (if applicable)
          const sellerTotal = sellerSubtotal + sellerShipping - sellerDiscount;

          const sellerItems = seller.items.map(it => `
            <a href="/product/${it.product_id}" style="text-decoration: none; color: inherit; display: block;">
              <div class="oi-item" style="cursor: pointer;">
                <div class="oi-thumb"><img src="${it.image_url || ''}" alt="${(it.product_name || '').replace(/"/g, '&quot;')}"/></div>
                <div class="oi-info">
                  <div class="oi-name">${it.product_name || ''}</div>
                  <div class="oi-meta">Qty: ${it.qty} • Price: ${toPeso(it.price)}</div>
                </div>
              </div>
            </a>
          `).join('');

          // Determine actions based on seller status
          let actionButtons = `<button type="button" class="btn-view" data-view-order="${seller.order_id}">View Details</button>`;
          actionButtons += ` <button type="button" class="btn-chat-seller" data-seller-id="${currentSellerId}" title="Chat with Seller"><i class="bi bi-chat-dots"></i></button>`;
          
          // Add rider chat button only if order has been picked up by rider
          if (sellerStatus === 'Pick Up' || sellerStatus === 'In Transit' || sellerStatus === 'Delivered') {
            actionButtons += ` <button type="button" class="btn-chat-rider" data-order-id="${seller.order_id}" title="Chat with Rider"><i class="bi bi-bicycle"></i></button>`;
          }
          
          if (sellerStatus === 'Pending') {
            actionButtons += ` <button type="button" class="btn-cancel-order" data-cancel-order="${seller.order_id}">Cancel Order</button>`;
          }
          if (sellerStatus === 'Delivered') {
            actionButtons += ` <button type="button" class="btn-confirm-order" data-confirm-order="${seller.order_id}">Order Received</button>`;
          }

          sellers.push(`
            <section class="order-card" data-order-id="${seller.order_id}">
              <header class="order-head">
                <div class="oh-left">
                  <div class="oh-code">Order No: <strong>${seller.order_id}</strong></div>
                  <div class="oh-seller">Seller: <strong>${seller.name}</strong></div>
                </div>
                <div class="oh-right">
                  <span class="oh-status">${sellerStatus}</span>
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

      // DEBUG: Log the order status from API
      console.log('[buyer-order-details] Order status from API:', data.status, 'Order ID:', orderId);
      
      // Use main order status directly instead of calculating from items
      let displayStatus = 'Pending';
      const orderStatus = String(data.status || '').toLowerCase();
      
      console.log('[buyer-order-details] Order status value:', orderStatus);
      
      // Map backend status to display status
      if (orderStatus === 'delivered') {
        displayStatus = 'Delivered (Awaiting Confirmation)';
      } else if (orderStatus === 'in_transit' || orderStatus === 'picked-up') {
        displayStatus = 'In Transit';
      } else if (orderStatus === 'accepted') {
        displayStatus = 'Pick Up';
      } else if (orderStatus === 'ready') {
        displayStatus = 'Packed';
      } else if (orderStatus === 'pending') {
        displayStatus = 'Pending';
      }
      
      console.log('[buyer-order-details] Mapped display status:', displayStatus);

      // Calculate seller-specific totals
      const sellerSubtotal = sellerItems.reduce((sum, item) => sum + (item.price * item.qty), 0);
      const sellerShipping = 50; // ₱50 per seller
      const sellerDiscount = 0; // Individual seller discount (if applicable)
      const sellerTotal = sellerSubtotal + sellerShipping - sellerDiscount;

      const items = sellerItems.map(it => {
        const isDelivered = (it.status || '').toLowerCase() === 'delivered';
        const hasProof = it.proof_of_delivery_url && it.proof_of_delivery_url.trim() !== '';
        return `
        <div class="mdi-item" style="margin-bottom: ${isDelivered ? '16px' : '0'};">
          <div class="mdi-thumb"><img src="${it.image_url || ''}" alt="${(it.product_name || '').replace(/"/g, '&quot;')}"/></div>
          <div class="mdi-info">
            <div class="mdi-name">${it.product_name}</div>
            <div class="mdi-meta">Qty: ${it.qty} • Price: ${toPeso(it.price)}</div>
            ${it.variant ? `<div class="mdi-variant">Variant: ${it.variant}</div>` : ''}
            ${isDelivered && hasProof ? `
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
            ` : isDelivered ? `
            <div style="margin-top:12px;padding-top:12px;border-top:1px solid #e5e7eb;">
              <div style="font-weight:600;color:#111;margin-bottom:8px;font-size:13px;">Proof of Delivery</div>
              <div style="padding:8px;background:#f9fafb;border-radius:6px;font-size:11px;color:#6b7280;">
                <i class="bi bi-info-circle"></i> Proof of delivery not yet uploaded by rider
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
          <div><strong>Status:</strong> ${displayStatus}</div>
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

      if (displayStatus === 'Delivered (Awaiting Confirmation)') {
        const reviewBtn = document.createElement('button');
        reviewBtn.className = 'btn-review-open';
        reviewBtn.textContent = 'Order Received';
        reviewBtn.addEventListener('click', () => openReview(orderId));
        modalFooter.appendChild(reviewBtn);
      } else {
        // Only allow cancel when NONE of the items progressed beyond pending
        const blocked = sellerItems.some(it => {
          const s = String(it.status || '').toLowerCase();
          return s === 'accepted' || s === 'picked-up' || s === 'picked up' || s === 'pickedup' || s === 'ready' || s === 'completed' || s === 'delivered';
        });
        if (!blocked) {
          const cancelBtn = document.createElement('button');
          cancelBtn.className = 'btn-cancel-order';
          cancelBtn.textContent = 'Cancel Order';
          cancelBtn.addEventListener('click', () => confirmCancel(orderId));
          modalFooter.appendChild(cancelBtn);
        }
      }
    } catch (e) {
      modalBody.innerHTML = '<div class="error">Error loading order details.</div>';
    }
  }

  async function confirmCancel(orderId) {
    const ok = await showConfirm('Are you sure you want to cancel this order?', 'Cancel Order', 'Keep Order');
    if (!ok) return;
    try {
      // Extract original order ID and seller ID from composite order ID
      const [originalOrderId, sellerId] = orderId.split('_');
      const res = await fetch('/api/buyer/orders/cancel', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
        body: JSON.stringify({ order_id: originalOrderId, seller_id: sellerId })
      });
      const data = await res.json();
      if (!res.ok || !data.ok) {
        let msg = 'Failed to cancel order.';
        if (data && data.error === 'not_pending') {
          msg = 'Order is already in transit/ready/completed and cannot be cancelled.';
        } else if (data && data.error === 'not_ongoing') {
          msg = 'Order is not in a cancellable state.';
        } else if (data && data.error) {
          msg = data.error;
        }
        showNotification(msg, 'error');
        return;
      }
      closeModal();
      // Show success message and redirect to cancelled orders
      showNotification('Order cancelled successfully!', 'success');
      setTimeout(() => {
        window.location.href = '/orders/cancelled';
      }, 1500);
    } catch (e) {
      showNotification('Error cancelling order.', 'error');
    }
  }

  async function confirmReceived(orderId) {
    const ok = await showConfirm('Confirm you have received the order?', 'Confirm', 'Not yet');
    if (!ok) return;
    try {
      // Extract original order ID and seller ID from composite order ID
      const [originalOrderId, sellerId] = orderId.split('_');
      const res = await fetch('/api/buyer/orders/confirm', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
        body: JSON.stringify({ order_id: originalOrderId, seller_id: sellerId })
      });
      const data = await res.json();
      if (!res.ok || !data.ok) {
        let msg = data && data.error ? data.error : 'Failed to confirm receipt.';
        if (msg === 'not_delivered') msg = 'All items must be delivered before you can confirm.';
        if (msg === 'not_confirmable') msg = 'Order is not confirmable.';
        showNotification(msg, 'error');
        return;
      }
      closeModal();
      showNotification('Order confirmed successfully!', 'success');
      // Refresh ongoing list; order should move to Completed page
      await fetchOngoing();
    } catch (e) {
      showNotification('Error confirming receipt.', 'error');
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
    const cancelBtn = e.target.closest('[data-cancel-order]');
    if (cancelBtn) {
      const orderId = cancelBtn.getAttribute('data-cancel-order');
      if (orderId) confirmCancel(orderId);
    }
    const confirmBtn = e.target.closest('[data-confirm-order]');
    if (confirmBtn) {
      const orderId = confirmBtn.getAttribute('data-confirm-order');
      if (orderId) confirmReceived(orderId);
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
            
            // Use main order status directly instead of calculating from items
            let displayStatus = 'Pending';
            const orderStatus = String(orderData.status || '').toLowerCase();
            
            // Map backend status to display status
            if (orderStatus === 'completed') {
              displayStatus = 'Completed';
            } else if (orderStatus === 'delivered') {
              displayStatus = 'Delivered';
            } else if (orderStatus === 'in_transit' || orderStatus === 'picked-up') {
              displayStatus = 'In Transit';
            } else if (orderStatus === 'accepted') {
              displayStatus = 'Pick Up';
            } else if (orderStatus === 'ready') {
              displayStatus = 'Packed';
            } else if (orderStatus === 'pending') {
              displayStatus = 'Pending';
            }
            
            orderCardHtml = `
              <div style="background: #f8f9fa; border: 1px solid #e0e0e0; border-radius: 12px; padding: 16px; margin: 8px 0; max-width: 400px;">
                <div style="font-weight: 600; font-size: 15px; margin-bottom: 12px; color: #333;">Order Details</div>
                <div style="display: flex; gap: 12px; margin-bottom: 12px;">
                  <img src="${productImage}" style="width: 80px; height: 80px; object-fit: cover; border-radius: 8px; border: 1px solid #ddd;" />
                  <div style="flex: 1;">
                    <div style="font-size: 14px; color: #555; margin-bottom: 4px;">${productName}</div>
                    <div style="font-size: 13px; color: #666;">${itemCount} Item${itemCount > 1 ? 's' : ''}, Total: ${toPeso(total)}</div>
                    <div style="font-size: 13px; color: #e74c3c; font-weight: 600; margin-top: 4px;">${displayStatus}</div>
                  </div>
                </div>
                <div style="font-size: 13px; color: #666; display: flex; align-items: center; gap: 8px;">
                  <span>Order ID</span>
                  <span style="color: #333; font-weight: 500;">${orderId}</span>
                  <button onclick="navigator.clipboard.writeText('${orderId}')" style="background: none; border: none; padding: 2px 4px; cursor: pointer; font-size: 11px; display: flex; align-items: center; justify-content: center;">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"></path><rect x="8" y="2" width="8" height="4" rx="1" ry="1"></rect></svg>
                  </button>
                </div>
              </div>
            `;
          }
        }
      } catch (e) {
        console.error('Error fetching order details:', e);
      }
    }

    // Let message_buyer.js handle conversation loading - just wait for it to load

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
                
                // Use main order status directly instead of calculating from items
                let displayStatus = 'Pending';
                const orderStatus = String(orderData.status || '').toLowerCase();
                
                // Map backend status to display status
                if (orderStatus === 'completed') {
                  displayStatus = 'Completed';
                } else if (orderStatus === 'delivered') {
                  displayStatus = 'Delivered';
                } else if (orderStatus === 'in_transit' || orderStatus === 'picked-up') {
                  displayStatus = 'In Transit';
                } else if (orderStatus === 'accepted') {
                  displayStatus = 'Pick Up';
                } else if (orderStatus === 'ready') {
                  displayStatus = 'Packed';
                } else if (orderStatus === 'pending') {
                  displayStatus = 'Pending';
                }
                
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
                        <div style="font-size: 13px; color: #e74c3c; font-weight: 600; margin-top: 2px;">${displayStatus}</div>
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
                  
                  // Use main order status directly instead of calculating from items
                  let displayStatus = 'Pending';
                  const orderStatus = String(orderData.status || '').toLowerCase();
                  
                  // Map backend status to display status
                  if (orderStatus === 'completed') {
                    displayStatus = 'Completed';
                  } else if (orderStatus === 'delivered') {
                    displayStatus = 'Delivered';
                  } else if (orderStatus === 'in_transit' || orderStatus === 'picked-up') {
                    displayStatus = 'In Transit';
                  } else if (orderStatus === 'accepted') {
                    displayStatus = 'Pick Up';
                  } else if (orderStatus === 'ready') {
                    displayStatus = 'Packed';
                  } else if (orderStatus === 'pending') {
                    displayStatus = 'Pending';
                  }
                  
                  const orderCardHtml = `
                    <div style="background: #f8f9fa; border: 1px solid #e0e0e0; border-radius: 12px; padding: 16px; margin: 8px 0; max-width: 400px;">
                      <div style="font-weight: 600; font-size: 15px; margin-bottom: 12px; color: #333;">Order Details</div>
                      <div style="display: flex; gap: 12px; margin-bottom: 12px;">
                        <img src="${productImage}" style="width: 80px; height: 80px; object-fit: cover; border-radius: 8px; border: 1px solid #ddd;" />
                        <div style="flex: 1;">
                          <div style="font-size: 14px; color: #555; margin-bottom: 4px;">${productName}</div>
                          <div style="font-size: 13px; color: #666;">${itemCount} Item${itemCount > 1 ? 's' : ''}, Total: ${toPeso(total)}</div>
                          <div style="font-size: 13px; color: #e74c3c; font-weight: 600; margin-top: 4px;">${displayStatus}</div>
                        </div>
                      </div>
                      <div style="font-size: 13px; color: #666; display: flex; align-items: center; gap: 8px;">
                        <span>Order ID</span>
                        <span style="color: #333; font-weight: 500;">${originalOrderId}</span>
                        <button onclick="navigator.clipboard.writeText('${originalOrderId}')" style="background: none; border: none; padding: 2px 4px; cursor: pointer; font-size: 11px; display: flex; align-items: center; justify-content: center;">
                          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"></path><rect x="8" y="2" width="8" height="4" rx="1" ry="1"></rect></svg>
                        </button>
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
                          <div style="font-size: 13px; color: #e74c3c; font-weight: 600; margin-top: 2px;">${displayStatus}</div>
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

  // Initial load
  await fetchOngoing();
});
