// Helper function to get status colors and icons
function getStatusColor(status) {
  const statusMap = {
    'pending': { bg: 'rgba(251, 191, 36, 0.2)', text: '#fbbf24', icon: 'bi-hourglass-split' },
    'ready': { bg: 'rgba(59, 130, 246, 0.2)', text: '#3b82f6', icon: 'bi-check-circle' },
    'in-transit': { bg: 'rgba(245, 158, 11, 0.2)', text: '#f59e0b', icon: 'bi-truck' },
    'delivered': { bg: 'rgba(16, 185, 129, 0.2)', text: '#10b981', icon: 'bi-check-circle-fill' },
    'completed': { bg: 'rgba(5, 150, 105, 0.2)', text: '#059669', icon: 'bi-check2-all' },
    'cancelled': { bg: 'rgba(239, 68, 68, 0.2)', text: '#ef4444', icon: 'bi-x-circle' },
    'accepted': { bg: 'rgba(168, 85, 247, 0.2)', text: '#a855f7', icon: 'bi-person-check' }
  };
  return statusMap[status?.toLowerCase()] || { bg: 'rgba(107, 114, 128, 0.2)', text: '#6b7280', icon: 'bi-question-circle' };
}

document.addEventListener('DOMContentLoaded', function() {
  const orderTabs = document.querySelectorAll('.order-tabs .tab');
  const listEl = document.getElementById('ordersList');
  const emptyEl = document.getElementById('emptyState');

  const toPeso = (n) => `₱${Number(n || 0).toFixed(2)}`;

  // Debug: Check if we're on seller page
  console.log('[seller-orders] Page loaded, checking authentication...');
  
  // Check if user is logged in by looking for seller info in the page
  const sellerNameEl = document.querySelector('[data-seller-name]');
  const sellerIdEl = document.querySelector('[data-seller-id]');
  const sellerName = sellerNameEl?.getAttribute('data-seller-name');
  const sellerId = sellerIdEl?.getAttribute('data-seller-id');
  const sellerStore = document.querySelector('.toolbar h1')?.textContent;
  
  console.log('[seller-orders] Seller name from page:', sellerName);
  console.log('[seller-orders] Seller ID from page:', sellerId);
  console.log('[seller-orders] Seller store from header:', sellerStore);
  
  // Check if seller information is available
  if (!sellerName || !sellerId) {
    console.error('[seller-orders] Seller information not found - user may not be logged in');
    if (listEl) {
      listEl.innerHTML = '<div style="text-align: center; padding: 40px; color: #ef4444;">Please log in to view orders</div>';
    }
    if (emptyEl) emptyEl.style.display = 'none';
    return;
  }

  const renderOrders = (rows) => {
    console.log('[seller-orders] renderOrders called with', rows.length, 'items');
    if (!Array.isArray(rows) || rows.length === 0) {
      if (listEl) listEl.innerHTML = '';
      if (emptyEl) emptyEl.style.display = 'flex';
      console.log('[seller-orders] No rows to display');
      return;
    }
    if (emptyEl) emptyEl.style.display = 'none';
    // CRITICAL: Group by order_id - ONE ROW PER UNIQUE ORDER
    const byOrder = new Map();
    rows.forEach(r => {
      const oid = r.order_id;
      if (!byOrder.has(oid)) {
        byOrder.set(oid, { order: r, items: [] });
        console.log('[seller-orders] New unique order:', oid);
      }
      byOrder.get(oid).items.push(r);
    });
    console.log('[seller-orders] Grouped into', byOrder.size, 'unique orders from', rows.length, 'items');
    const html = Array.from(byOrder.values()).map(({ order, items }) => {
      const date = order.created_at ? new Date(order.created_at).toLocaleString() : '';
      const allStatuses = items.map(i => (i.status || 'pending').toLowerCase());
      // Determine overall status with priority order
      let overall = 'pending';
      if (allStatuses.every(s => s === 'completed')) {
        overall = 'completed';
      } else if (allStatuses.every(s => s === 'cancelled')) {
        overall = 'cancelled';
      } else if (allStatuses.every(s => s === 'delivered')) {
        overall = 'delivered';
      } else if (allStatuses.every(s => s === 'in_transit' || s === 'picked-up' || s === 'in-transit')) {
        overall = 'in-transit';
      } else if (allStatuses.every(s => s === 'ready')) {
        overall = 'ready';
      } else if (allStatuses.some(s => s === 'delivered')) {
        overall = 'delivered';
      } else if (allStatuses.some(s => s === 'in_transit' || s === 'picked-up' || s === 'in-transit')) {
        overall = 'in-transit';
      } else if (allStatuses.some(s => s === 'ready')) {
        overall = 'ready';
      } else if (allStatuses.some(s => s === 'pending' || s === 'ongoing')) {
        overall = 'pending';
      } else {
        overall = allStatuses[0] || 'pending';
      }
      const totalQty = items.reduce((a, i) => a + Number(i.qty || 0), 0);
      const totalPrice = items.reduce((a, i) => a + Number(i.price || 0) * Number(i.qty || 0), 0);
      const firstImg = (items[0] && items[0].image_url) || '';
      const names = items.map(i => i.product_name).join(', ');
      return `
        <div class="order-row" data-order-id="${order.order_id}" data-status="${overall}">
          <div>${order.order_id}</div>
          <div>${date}</div>
          <div>${(order.full_name || '').toString()}</div>
          <div class="order-prod">
            
            <span class="order-prod-name">${names}</span>
          </div>
          <div>${totalQty}</div>
          <div>${toPeso(totalPrice)}</div>
          <div><span class="order-status status-${overall}">${overall}</span></div>
          <div class="action">
            ${overall === 'pending' ? `<button class="ready-bulk-btn" data-order-id="${order.order_id}">Mark All Ready</button>` : ''}
          </div>
        </div>`;
    }).join('');

    if (listEl) {
      listEl.innerHTML = html;
      console.log('[seller-orders] Rendered', byOrder.size, 'unique order rows');
    }
  };

  // Create details modal once
  function ensureOrderDetailsModal() {
    let el = document.getElementById('sellerOrderDetailsModal');
    if (el) return el;
    el = document.createElement('div');
    el.id = 'sellerOrderDetailsModal';
    el.setAttribute('hidden','');
    el.innerHTML = `
      <div class="sod-backdrop">
        <div class="sod-dialog" role="dialog" aria-modal="true">
          <div class="sod-head">
            <h3 class="sod-title">Order</h3>
            <button type="button" class="sod-close">
              ×
            </button>
          </div>
          <div class="sod-body">
            <div class="sod-header"></div>
            <div class="sod-items"></div>
          </div>
          <div class="sod-footer">
          </div>
        </div>
      </div>`;
    document.body.appendChild(el);
    // Close only when clicking the backdrop, not the dialog
    const backdrop = el.querySelector('.sod-backdrop');
    if (backdrop) {
      backdrop.addEventListener('click', (e) => { 
        if (e.target === backdrop) el.setAttribute('hidden',''); 
      });
    }
    const close = el.querySelector('.sod-close');
    if (close) close.addEventListener('click', () => el.setAttribute('hidden',''));
    return el;
  }

  async function openOrderDetails(orderId) {
    const modal = ensureOrderDetailsModal();
    const title = modal.querySelector('.sod-title');
    const headerBox = modal.querySelector('.sod-header');
    const itemsBox = modal.querySelector('.sod-items');
    const footerBox = modal.querySelector('.sod-footer');
    const bodyBox = modal.querySelector('.sod-body');
    
    // Clear all existing content including shipping and summary divs
    if (headerBox) headerBox.innerHTML = '<div style="padding:16px;color:#666;">Loading…</div>';
    if (itemsBox) itemsBox.innerHTML = '';
    if (footerBox) footerBox.innerHTML = '';
    
    // Remove any existing shipping divs
    if (bodyBox) {
      const existingShipping = bodyBox.querySelector('.sod-shipping');
      if (existingShipping) existingShipping.remove();
      const existingSummary = bodyBox.querySelector('.sod-summary');
      if (existingSummary) existingSummary.remove();
    }
    try {
      const res = await fetch(`/api/seller/orders/details?order_id=${encodeURIComponent(String(orderId))}`, { credentials: 'same-origin', cache: 'no-store' });
      const data = await res.json();
      if (!res.ok || !data || data.ok === false) throw new Error(data && data.error || 'Failed to load');
      const h = data.header || {};
      const items = Array.isArray(data.items) ? data.items : [];
      if (title) title.textContent = `Order Details`;
      
      // Get seller name - try to get from page context or use default
      let sellerName = 'Unknown Seller';
      try {
        // Try to get from a data attribute or global variable if available
        const sellerNameEl = document.querySelector('[data-seller-name]');
        if (sellerNameEl) {
          sellerName = sellerNameEl.getAttribute('data-seller-name');
        } else {
          // Try to get from page title or header
          const pageTitle = document.querySelector('.toolbar h1');
          if (pageTitle && pageTitle.textContent.includes('Seller')) {
            // Could extract from page context if available
          }
        }
      } catch (e) {
        // Use default
      }
      // Determine overall status from items first
      const allStatuses = items.map(i => (i.status || 'pending').toLowerCase());
      let overall = 'pending';
      if (allStatuses.every(s => s === 'completed')) {
        overall = 'completed';
      } else if (allStatuses.every(s => s === 'cancelled')) {
        overall = 'cancelled';
      } else if (allStatuses.every(s => s === 'delivered')) {
        overall = 'delivered';
      } else if (allStatuses.every(s => s === 'in_transit' || s === 'picked-up' || s === 'in-transit')) {
        overall = 'in-transit';
      } else if (allStatuses.every(s => s === 'ready')) {
        overall = 'ready';
      } else if (allStatuses.some(s => s === 'delivered')) {
        overall = 'delivered';
      } else if (allStatuses.some(s => s === 'in_transit' || s === 'picked-up' || s === 'in-transit')) {
        overall = 'in-transit';
      } else if (allStatuses.some(s => s === 'ready')) {
        overall = 'ready';
      } else if (allStatuses.some(s => s === 'pending' || s === 'ongoing')) {
        overall = 'pending';
      } else {
        overall = allStatuses[0] || 'pending';
      }
      
      if (headerBox) headerBox.innerHTML = `
        <div>
          <div style="font-size: 10px; line-height: 1.2;"><strong>Order No:</strong> ${h.order_no || h.order_id || ''}</div>
        </div>
        ${h.seller_name ? `
        <div>
          <div style="font-size: 10px; line-height: 1.2;"><strong>Seller:</strong> ${h.seller_name}</div>
        </div>` : ''}
        <div>
          <div style="font-size: 10px; line-height: 1.2;"><strong>Status:</strong> ${overall.charAt(0).toUpperCase() + overall.slice(1)}</div>
        </div>`;
      
      // Precompute whether to show a single order-level POD block
      const headerPodUrl = (h.proof_of_delivery_url || '').toString().trim();
      const multiDelivered = Array.isArray(items) && items.length >= 2 && items.some(it => ['completed','delivered'].includes((it.status||'').toLowerCase()));
      const showOrderPodBlock = (headerPodUrl !== '') || multiDelivered;
      const podUrlToShow = headerPodUrl !== '' ? headerPodUrl : '';

      // Add shipping info (customer information)
      if (bodyBox && h.shipping !== undefined) {
        // Remove any existing shipping div first
        const existingShipping = bodyBox.querySelector('.sod-shipping');
        if (existingShipping) existingShipping.remove();
        
        const shippingDiv = document.createElement('div');
        shippingDiv.className = 'sod-shipping';
        shippingDiv.innerHTML = `
          <div><strong>Name:</strong> ${(h.full_name||'').toString() || ''}</div>
          <div><strong>Email:</strong> ${(h.email||'').toString() || ''}</div>
          <div><strong>Phone:</strong> ${(h.phone||'No phone')}</div>
          <div><strong>Address:</strong> ${(h.address||'No address provided')}</div>
          <div><strong>Order Date:</strong> ${h.created_at ? new Date(h.created_at).toLocaleString() : ''}</div>
        `;
        bodyBox.insertBefore(shippingDiv, itemsBox);
        // Render a single Proof-of-Delivery block for the order when appropriate
        try {
          if (showOrderPodBlock) {
            const podHeader = document.createElement('div');
            podHeader.className = 'sod-pod-header';
            podHeader.style.marginTop = '12px';
            podHeader.style.padding = '12px';
            podHeader.style.borderRadius = '8px';
            podHeader.style.background = 'rgba(255,255,255,0.02)';
            podHeader.style.border = '1px solid rgba(255,255,255,0.04)';
            podHeader.innerHTML = `
              <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;">
                <div style="font-size:13px;color:#e5e7eb;font-weight:700;">Proof of Delivery (Order)</div>
                ${podUrlToShow ? `<div style="font-size:12px;color:#9ca3af;">Proof uploaded</div>` : `<div style="font-size:12px;color:#9ca3af;">No proof uploaded</div>`}
              </div>
              ${podUrlToShow ? `
                <div style="display:flex;gap:12px;align-items:center;margin-top:8px;">
                  <img src="${podUrlToShow}" alt="POD" style="width:100px;height:100px;object-fit:cover;border-radius:8px;cursor:pointer;border:1px solid rgba(255,255,255,0.04);" onclick="window.open('${podUrlToShow}','_blank')" onerror="this.onerror=null;this.style.display='none'">
                  <div style="flex:1;display:flex;flex-direction:column;justify-content:center;">
                    <div style="font-size:14px;color:#cbd5e1;font-weight:600;">Proof uploaded</div>
                    <div style="margin-top:8px;"><button type="button" class="btn-view-pod" data-pod-url="${podUrlToShow}" style="border:1px solid rgba(255,255,255,0.06);background:transparent;color:#fff;padding:8px 12px;border-radius:8px;cursor:pointer;">Open Full Image</button></div>
                  </div>
                </div>
              ` : ''}
            `;
            bodyBox.insertBefore(podHeader, itemsBox);
          }
        } catch (err) {}
      }
      if (itemsBox) itemsBox.innerHTML = items.map(it => {
        const orderPodExists = showOrderPodBlock;
        const hasProof = it.proof_of_delivery_url && it.proof_of_delivery_url.toString().trim() !== '';
        const isCompleted = ['completed','delivered'].includes((it.status||'').toLowerCase());
        const productImg = it.image_url || '';
        const podUrl = it.proof_of_delivery_url || '';
        return `
        <div class="sod-item" style="display:flex;gap:16px;align-items:flex-start;padding:12px 0;border-bottom:1px solid rgba(255,255,255,0.02);">
          <div style="display:flex;gap:12px;flex:1;align-items:flex-start;">
            <div class="sod-thumb" style="width:84px;height:84px;flex:0 0 84px;">
              ${productImg ? `<img src="${productImg}" alt="${(it.product_name||'').toString().replace(/"/g, '&quot;')}" style="width:100%;height:100%;object-fit:cover;border-radius:6px;" onerror="this.onerror=null;this.style.display='none'">` : `<div style="width:100%;height:100%;background:rgba(255,255,255,0.02);border-radius:6px;"></div>`}
            </div>
            <div class="sod-info" style="flex:1;">
              <div class="sod-name" style="font-weight:700;margin-bottom:6px;color:#fff;">${(it.product_name||'').toString()}</div>
              <div class="sod-meta" style="font-size:13px;color:#cbd5e1;">Qty: ${Number(it.qty||0)} • Price: ₱${Number(it.price||0).toLocaleString(undefined,{minimumFractionDigits:2,maximumFractionDigits:2})}</div>
              ${it.variant ? `<div class="sod-variant" style="margin-top:6px;color:#9ca3af;">Variant: ${it.variant}</div>` : ''}
            </div>
          </div>
          <div style="width:240px;display:flex;flex-direction:column;align-items:flex-end;gap:8px;">
            <div style="font-weight:700;color:#fff;">₱${(Number(it.price||0) * Number(it.qty||0)).toLocaleString(undefined,{minimumFractionDigits:2,maximumFractionDigits:2})}</div>
            ${isCompleted ? `
              ${orderPodExists ? '' : `
              <div class="sod-pod" style="width:100%;text-align:left;">
                <div style="font-size:12px;color:#bdbdbd;margin-bottom:6px;font-weight:600;">Proof of Delivery</div>
                ${hasProof ? `
                  <div style="display:flex;gap:10px;align-items:center;">
                    <img src="${podUrl}" alt="POD" style="width:84px;height:84px;object-fit:cover;border-radius:6px;cursor:pointer;border:1px solid rgba(255,255,255,0.04);" onclick="window.open('${podUrl}','_blank')" onerror="this.onerror=null;this.style.display='none'">
                    <div style="flex:1;">
                      <div style="font-size:13px;color:#cbd5e1;">Proof uploaded</div>
                      <div style="margin-top:6px;"><button type="button" class="btn-view-pod" data-pod-url="${podUrl}" style="border:1px solid rgba(255,255,255,0.06);background:transparent;color:#fff;padding:6px 10px;border-radius:6px;cursor:pointer;">Open Full Image</button></div>
                    </div>
                  </div>
                ` : `
                  <div style="font-size:13px;color:#9ca3af;">No proof uploaded</div>
                `}
              </div>
              `}
            ` : ''}
          </div>
        </div>`;
      }).join('');
      
      // Attach Proof-of-Delivery open handlers (if any)
      setTimeout(() => {
        try {
          const podBtns = modal.querySelectorAll('.btn-view-pod');
          podBtns.forEach(b => {
            b.onclick = function(e) {
              e.preventDefault();
              e.stopPropagation();
              const url = this.getAttribute('data-pod-url');
              if (url) window.open(url, '_blank');
            };
          });
        } catch (err) {}
      }, 50);

      // Add summary
      const subtotal = items.reduce((sum, it) => sum + (Number(it.price||0) * Number(it.qty||0)), 0);
      const shipping = Number(h.shipping||0);
      const total = subtotal + shipping;
      
      // Remove any existing summary div first
      if (bodyBox) {
        const existingSummary = bodyBox.querySelector('.sod-summary');
        if (existingSummary) existingSummary.remove();
      }
      
      const summaryDiv = document.createElement('div');
      summaryDiv.className = 'sod-summary';
      summaryDiv.innerHTML = `
        <div>
          <span>Subtotal</span>
          <strong>₱${subtotal.toLocaleString(undefined,{minimumFractionDigits:2,maximumFractionDigits:2})}</strong>
        </div>
        <div>
          <span>Shipping</span>
          <strong>₱${shipping.toLocaleString(undefined,{minimumFractionDigits:2,maximumFractionDigits:2})}</strong>
        </div>
        <div>
          <span class="sod-total">Total</span>
          <span class="sod-total">₱${total.toLocaleString(undefined,{minimumFractionDigits:2,maximumFractionDigits:2})}</span>
        </div>
      `;
      if (bodyBox && itemsBox) {
        bodyBox.insertBefore(summaryDiv, itemsBox.nextSibling);
      }

      // Add chat buttons to footer (show rider chat only when rider accepted the order)
      if (footerBox) {
        const showRiderChat = ['accepted', 'picked-up', 'in-transit', 'delivered'].includes(overall);
        const showPrintWaybill = overall === 'pending';
        
        const printWaybillBtnHtml = showPrintWaybill ? `
          <button type="button" class="btn-print-waybill" data-order-id="${h.order_id || ''}" style="border:none;background:rgba(255,255,255,0.1);color:#ffffff;padding:10px 16px;border-radius:8px;font-size:13px;font-weight:500;cursor:pointer;display:flex;align-items:center;justify-content:center;gap:6px;transition:all 0.2s;backdrop-filter:blur(4px);-webkit-backdrop-filter:blur(4px);border:1px solid rgba(255,255,255,0.1);">
            <i class="bi bi-printer" style="font-size:13px;"></i> Print Waybill
          </button>` : '';
        
        const riderBtnHtml = showRiderChat ? `
          <button type="button" class="btn-chat-rider" data-order-id="${h.order_id || ''}">
            <i class="bi bi-bicycle"></i> Chat with Rider
          </button>` : '';

        footerBox.innerHTML = `
          <div style="display:flex;gap:12px;width:100%;align-items:center;flex-wrap:wrap;">
            <button type="button" class="btn-chat-buyer" data-buyer-id="${h.buyer_id || ''}" data-buyer-name="${(h.full_name || 'Buyer').toString().replace(/"/g, '&quot;')}">
              <i class="bi bi-chat-dots"></i> Chat with ${(h.full_name || 'Buyer').toString()}
            </button>
            ${printWaybillBtnHtml}
            ${riderBtnHtml}
          </div>
        `;
        
        // Add direct click handlers
        setTimeout(() => {
          const printWaybillBtn = footerBox.querySelector('.btn-print-waybill');
          if (printWaybillBtn) {
            printWaybillBtn.onclick = function(e) {
              e.preventDefault();
              e.stopPropagation();
              const orderId = this.getAttribute('data-order-id');
              if (orderId) {
                printWaybill(orderId);
              }
            };
          }
          
          const buyerBtn = footerBox.querySelector('.btn-chat-buyer');
          if (buyerBtn) {
            buyerBtn.onclick = function(e) {
              e.preventDefault();
              e.stopPropagation();
              const buyerId = this.getAttribute('data-buyer-id');
              const buyerName = this.getAttribute('data-buyer-name');
              if (buyerId) {
                modal.setAttribute('hidden', '');
                openChatWithBuyer(buyerId, buyerName);
              }
            };
          }
          
          const riderBtn = footerBox.querySelector('.btn-chat-rider');
          if (riderBtn) {
            riderBtn.onclick = function(e) {
              e.preventDefault();
              e.stopPropagation();
              const orderId = this.getAttribute('data-order-id');
              if (orderId) {
                modal.setAttribute('hidden', '');
                openChatWithRider(orderId);
              }
            };
          }
        }, 100);
      }
      
      modal.removeAttribute('hidden');
    } catch (e) {
      alert('Failed to load order details.');
    }
  }

  // Row click → open details
  document.addEventListener('click', function(e) {
    const row = e.target.closest('.order-row');
    if (!row) return;
    // ignore clicks on action buttons inside the row
    if (e.target.closest('.ready-bulk-btn') || e.target.closest('.ready-btn')) return;
    const oid = row.getAttribute('data-order-id');
    if (oid) openOrderDetails(oid);
  });
  
  // Function to print waybill
  function printWaybill(orderId) {
    try {
      // Open waybill in new window for printing
      const printWindow = window.open(`/seller/orders/waybill/${orderId}`, '_blank');
      if (!printWindow) {
        alert('Please allow popups to print waybill');
      }
    } catch (e) {
      console.error('Error opening waybill:', e);
      alert('Failed to open waybill. Please try again.');
    }
  }

  // Function to open chat with buyer
  async function openChatWithBuyer(buyerId, buyerName) {
    const chatWindow = document.getElementById('chatWindow');
    if (!chatWindow) {
      alert('Chat window not available');
      return;
    }
    
    // Always refresh seller threads
    if (typeof fetchSellerThreads === 'function') {
      await fetchSellerThreads();
    }

    // Open chat window
    chatWindow.classList.add('active');
    
    // Call the function from message_button.js after a micro delay so list is painted
    setTimeout(() => {
      if (typeof openConversationByBuyer === 'function') {
        openConversationByBuyer(buyerId, buyerName);
      } else {
        console.error('openConversationByBuyer function not found');
        alert('Chat functionality not loaded yet. Please refresh the page.');
      }
    }, 50);
  }
  
  // Function to open chat with rider
  async function openChatWithRider(orderId) {
    const chatWindow = document.getElementById('chatWindow');
    if (!chatWindow) {
      alert('Chat window not available');
      return;
    }
    // Best-effort: ensure server-side rider conversation exists (and validate rider assignment)
    try {
      const res = await fetch(`/seller/rider_chat/thread?order_id=${encodeURIComponent(String(orderId))}`, { credentials: 'same-origin', cache: 'no-store' });
      if (res.ok) {
        const data = await res.json().catch(() => null);
        if (data && data.ok === true && data.rider === null) {
          alert('No rider is assigned to this order yet. Rider chat will appear once a rider accepts or picks up the order.');
        }
      }
    } catch {}

    // Refresh both buyer and rider threads to keep list complete
    if (typeof fetchSellerThreads === 'function') {
      await fetchSellerThreads();
    }
    if (typeof fetchSellerRiderThreads === 'function') {
      await fetchSellerRiderThreads();
    }
    chatWindow.classList.add('active');
    setTimeout(() => {
      if (typeof openConversationByOrder === 'function') {
        openConversationByOrder(orderId);
      } else {
        console.error('openConversationByOrder function not found');
        alert('Chat functionality not loaded yet. Please refresh the page.');
      }
    }, 50);
  }

  // Delegate click for Mark Ready (single item) and bulk button
  document.addEventListener('click', async function(e) {
    const btn = e.target.closest('.ready-btn');
    if (!btn) return;
    const itemId = btn.getAttribute('data-item-id');
    if (!itemId) return;
    const original = btn.textContent;
    btn.textContent = 'Marking…';
    btn.disabled = true;
    try {
      const res = await fetch('/api/seller/orders/ready', {
        method: 'POST',
        headers: { 'Accept': 'application/json', 'Content-Type': 'application/json' },
        body: JSON.stringify({ item_id: Number(itemId) })
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok || !data.ok) {
        throw new Error(data.error || 'Failed to update');
      }
      // Switch to Ready for Pickup tab and reload
      if (orderTabs && orderTabs.length) {
        orderTabs.forEach(t => t.classList.remove('is-active'));
        const readyTab = document.querySelector('.order-tabs .tab[data-status="ready"]');
        if (readyTab) readyTab.classList.add('is-active');
      }
      await loadOrders('ready');
    } catch (err) {
      btn.disabled = false;
      btn.textContent = original;
      console.error('[seller_orders] mark ready failed:', err);
      alert('Failed to mark as ready.');
    }
  });

  // Bulk: Mark all items in an order as ready
  document.addEventListener('click', async function(e) {
    const bulkBtn = e.target.closest('.ready-bulk-btn');
    if (!bulkBtn) return;
    const orderId = bulkBtn.getAttribute('data-order-id');
    if (!orderId) return;
    const originalText = bulkBtn.textContent;
    bulkBtn.textContent = 'Marking…';
    bulkBtn.disabled = true;
    try {
      console.log('[seller_orders] Marking order ready:', orderId);
      const res = await fetch('/api/seller/orders/ready-bulk', {
        method: 'POST',
        headers: { 'Accept': 'application/json', 'Content-Type': 'application/json' },
        body: JSON.stringify({ order_id: Number(orderId) })
      });
      console.log('[seller_orders] Response status:', res.status);
      const data = await res.json().catch(() => ({}));
      console.log('[seller_orders] Response data:', data);
      
      // Check if response indicates success
      if (!res.ok && !data.ok) {
        const errorMsg = data.error || `HTTP ${res.status}`;
        throw new Error(errorMsg);
      }
      
      // Explicit check for ok flag
      if (data.ok === false) {
        throw new Error(data.error || 'Failed to update');
      }
      
      if (data.ok === true) {
        console.log('[seller_orders] Successfully marked ready, reloading orders');
        const active = document.querySelector('.order-tabs .tab.is-active');
        const status = active ? active.getAttribute('data-status') : '';
        await loadOrders(status || '');
      }
    } catch (err) {
      console.error('[seller_orders] mark ready bulk failed:', err.message);
      alert('Failed to mark as ready: ' + err.message);
    } finally {
      bulkBtn.disabled = false;
      bulkBtn.textContent = originalText;
    }
  });

  // Make loadOrders globally accessible for real-time updates
  let isLoadingOrders = false;  // FLAG to prevent concurrent loads
  
  window.loadOrders = async (status = '') => {
    // Prevent concurrent requests
    if (isLoadingOrders) {
      console.log('[seller-orders] Already loading, skipping duplicate request');
      return;
    }
    
    isLoadingOrders = true;
    
    try {
      // Always include status parameter, even if empty (for "All Orders")
      const qs = `?status=${encodeURIComponent(status)}`;
      
      // Use the original working API
      let fetchUrl = `/api/seller/orders${qs}&t=${Date.now()}`;
      console.log('[seller-orders] Fetching from API:', fetchUrl);
      
      let res = await fetch(fetchUrl, { 
        cache: 'no-store',
        headers: { 'Cache-Control': 'no-cache, no-store, must-revalidate' },
        credentials: 'same-origin'  // Important for authentication
      });
      
      if (!res.ok) {
        if (res.status === 401) {
          // Unauthorized - likely not logged in
          if (listEl) {
            listEl.innerHTML = '<div style="text-align: center; padding: 40px; color: #ef4444;">Please log in to view orders</div>';
          }
          if (emptyEl) emptyEl.style.display = 'none';
          return;
        }
        throw new Error(`HTTP ${res.status}: ${res.statusText}`);
      }
      
      const data = await res.json();
      console.log('[seller-orders] API returned', data.length || 'unknown', 'items');
      
      // Check if data is an error object
      if (data && data.error) {
        throw new Error(data.error);
      }
      
      // Ensure data is an array
      const ordersData = Array.isArray(data) ? data : [];
      
      // Render immediately - don't wait
      renderOrders(ordersData);
      
    } catch (e) {
      console.error('[seller_orders] loadOrders failed:', e);
      // Show error only if no data yet
      if (!listEl || listEl.innerHTML === '<div style="text-align: center; padding: 20px; color: #666;">Loading...</div>') {
        if (listEl) {
          listEl.innerHTML = `<div style="text-align: center; padding: 40px; color: #ef4444;">Error: ${e.message}</div>`;
        }
      }
      if (emptyEl) emptyEl.style.display = 'none';
    } finally {
      isLoadingOrders = false;  // RESET flag when done
    }
  };

  if (orderTabs && orderTabs.length > 0) {
    orderTabs.forEach(tab => {
      tab.addEventListener('click', function() {
        // Show loading indicator on the tab
        const originalText = this.textContent;
        this.innerHTML = `<span class="loading-spinner"></span>`;
        this.style.opacity = '0.7';
        
        // Reset other tabs
        orderTabs.forEach(t => {
          if (t !== this) {
            t.classList.remove('is-active');
            t.style.opacity = '1';
            // Restore original text for other tabs if they have loading spinner
            if (t.innerHTML.includes('loading-spinner')) {
              t.textContent = t.textContent.replace(' Loading...', '').trim();
            }
          }
        });
        
        this.classList.add('is-active');
        const status = this.getAttribute('data-status') || '';
        
        window.loadOrders(status).finally(() => {
          // Restore tab text after loading
          this.innerHTML = originalText;
          this.style.opacity = '1';
        });
      });
    });
  }

  // initial load - get status from active tab
  const activeTab = document.querySelector('.order-tabs .tab.is-active');
  const initialStatus = activeTab ? (activeTab.getAttribute('data-status') || '') : '';
  window.loadOrders(initialStatus);
});
