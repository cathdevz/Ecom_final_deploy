// Rider Orders Management
let currentOrders = [];
let currentStatus = 'available';

const toPeso = (n) => `₱${Number(n || 0).toFixed(2)}`;

// Sample data for demonstration
const sampleOrders = {
  available: [
    {
      id: 'ORD001',
      pickupLocation: 'SM Mall, Quezon City',
      deliveryAddress: '123 Main St, Barangay 1',
      customerName: 'Juan Dela Cruz',
      customerPhone: '09123456789',
      fee: '₱50',
      status: 'available'
    },
    {
      id: 'ORD003',
      pickupLocation: 'Robinsons Place, Manila',
      deliveryAddress: '789 Pine St, Barangay 3',
      customerName: 'Pedro Santos',
      customerPhone: '09111222333',
      fee: '₱65',
      status: 'available'
    }
  ],
  accepted: [
    {
      id: 'ORD002',
      pickupLocation: 'Robinsons Mall, Manila',
      deliveryAddress: '456 Oak St, Barangay 2',
      customerName: 'Maria Santos',
      customerPhone: '09876543210',
      fee: '₱45',
      status: 'accepted'
    }
  ],
  'picked-up': [],
  delivered: [],
  completed: []
};

// Bulk: mark all picked-up items for this order as delivered
async function markDeliveredBulk(orderId) {
  if (!orderId) return;
  const confirmed = await confirm('Mark all picked-up items for this order as delivered?');
  if (!confirmed) return;
  try {
    const res = await fetch('/api/rider/orders/deliver-bulk', {
      method: 'POST',
      headers: { 'Accept': 'application/json', 'Content-Type': 'application/json' },
      credentials: 'same-origin',
      body: JSON.stringify({ order_id: Number(orderId) })
    });
    const txt = await res.text();
    let data = {}; try { data = JSON.parse(txt); } catch (_) {}
    if (!res.ok || !data.ok) throw new Error((data && data.error) || txt || 'Failed to deliver');
    showNotification('Order delivered successfully!', 'success');
    // Switch to Delivered tab
    document.querySelectorAll('.order-tabs .tab').forEach(t => t.classList.remove('is-active'));
    const tab = document.querySelector('.order-tabs .tab[data-status="delivered"]');
    if (tab) tab.classList.add('is-active');
    currentStatus = 'delivered';
    await loadOrders('delivered');
  } catch (e) {
    console.error('[rider_orders] bulk deliver failed:', e);
    showNotification(String(e && e.message || 'Failed to mark delivered.'), 'info');
  }
}


// Initialize the page
document.addEventListener('DOMContentLoaded', function() {
  initializePage();
  setupEventListeners();
  loadOrders('available');
});

function initializePage() {
  // Set initial rider status
  updateRiderStatus('online');
}

function setupEventListeners() {
  // Tab switching
  const tabs = document.querySelectorAll('.order-tabs .tab');
  tabs.forEach(tab => {
    tab.addEventListener('click', function() {
      const status = this.dataset.status;
      switchTab(status);
    });
  });

  // Search functionality
  const searchInput = document.querySelector('.search input');
  searchInput.addEventListener('input', function() {
    filterOrders(this.value);
  });
}

function switchTab(status) {
  // Update active tab
  document.querySelectorAll('.order-tabs .tab').forEach(tab => {
    tab.classList.remove('is-active');
  });
  document.querySelector(`[data-status="${status}"]`).classList.add('is-active');
  
  // Update current status and load orders
  currentStatus = status;
  loadOrders(status);
}

async function loadOrders(status) {
  const ordersList = document.getElementById('ordersList');
  const emptyState = document.getElementById('emptyState');
  
  // CRITICAL: Clear the DOM completely
  ordersList.innerHTML = '';
  
  console.log(`[rider-orders] Loading orders with status: ${status}`);
  
  // Get orders for the current status
  let orders = [];
  if (status === 'available') {
    try {
      const res = await fetch(`/api/rider/orders?status=available&t=${Date.now()}`, { 
        headers: { 'Accept': 'application/json' },
        cache: 'no-store'
      });
      if (res.ok) {
        const data = await res.json();
        console.log(`[rider-orders] API returned ${data.length} items`);
        
        // CRITICAL: Deduplicate by order_id before processing
        const seenOrderIds = new Set();
        orders = (Array.isArray(data) ? data : [])
          .filter(r => {
            const oid = r.order_id;
            if (seenOrderIds.has(oid)) {
              console.log(`[rider-orders] ⚠️ Skipping duplicate order_id: ${oid}`);
              return false;
            }
            seenOrderIds.add(oid);
            return true;
          })
          .map(r => ({
            id: r.order_id,
            orderNo: r.order_no || String(r.order_id || ''),
            itemId: r.item_id,
            pickupLocation: r.pickup_location || '',
            deliveryAddress: r.delivery_address || '',
            customerName: r.full_name || '',
            customerPhone: r.phone || '',
            fee: toPeso(r.shipping_fee || 0),
            shipping: Number(r.shipping_fee || 0),
            status: 'available'
          }));
        
        console.log(`[rider-orders] After dedup: ${orders.length} unique orders`);
      }
    } catch (_) {
      orders = [];
    }
  } else {
    if (status === 'accepted') {
      try {
        const res = await fetch(`/api/rider/orders?status=accepted&t=${Date.now()}`, { 
          headers: { 'Accept': 'application/json' },
          cache: 'no-store'
        });
        if (res.ok) {
          const data = await res.json();
          console.log(`[rider-orders] API returned ${data.length} items for accepted`);
          
          // CRITICAL: Deduplicate by order_id
          const seenOrderIds = new Set();
          orders = (Array.isArray(data) ? data : [])
            .filter(r => {
              const oid = r.order_id;
              if (seenOrderIds.has(oid)) {
                console.log(`[rider-orders] ⚠️ Skipping duplicate order_id: ${oid}`);
                return false;
              }
              seenOrderIds.add(oid);
              return true;
            })
            .map(r => ({
              id: r.order_id,
              orderNo: r.order_no || String(r.order_id || ''),
              itemId: r.item_id,
              pickupLocation: r.pickup_location || '',
              deliveryAddress: r.delivery_address || '',
              customerName: r.full_name || '',
              customerPhone: r.phone || '',
              fee: toPeso(r.shipping_fee || 0),
              shipping: Number(r.shipping_fee || 0),
              status: 'accepted'
            }));
          
          console.log(`[rider-orders] After dedup: ${orders.length} unique orders`);
        }
      } catch (_) {
        orders = [];
      }
    } else if (status === 'picked-up') {
      try {
        const res = await fetch(`/api/rider/orders?status=picked-up&t=${Date.now()}`, { 
          headers: { 'Accept': 'application/json' },
          cache: 'no-store'
        });
        if (res.ok) {
          const data = await res.json();
          console.log(`[rider-orders] API returned ${data.length} items for picked-up`);
          
          // CRITICAL: Deduplicate by order_id
          const seenOrderIds = new Set();
          orders = (Array.isArray(data) ? data : [])
            .filter(r => {
              const oid = r.order_id;
              if (seenOrderIds.has(oid)) {
                console.log(`[rider-orders] ⚠️ Skipping duplicate order_id: ${oid}`);
                return false;
              }
              seenOrderIds.add(oid);
              return true;
            })
            .map(r => ({
              id: r.order_id,
              orderNo: r.order_no || String(r.order_id || ''),
              itemId: r.item_id,
              pickupLocation: r.pickup_location || '',
              deliveryAddress: r.delivery_address || '',
              customerName: r.full_name || '',
              customerPhone: r.phone || '',
              fee: toPeso(r.shipping_fee || 0),
              shipping: Number(r.shipping_fee || 0),
              status: 'picked-up'
            }));
          
          console.log(`[rider-orders] After dedup: ${orders.length} unique orders`);
        }
      } catch (_) {
        orders = [];
      }
    } else if (status === 'delivered') {
      try {
        const res = await fetch(`/api/rider/orders?status=delivered&t=${Date.now()}`, { 
          headers: { 'Accept': 'application/json' },
          cache: 'no-store'
        });
        if (res.ok) {
          const data = await res.json();
          console.log(`[rider-orders] API returned ${data.length} items for delivered`);
          
          // CRITICAL: Deduplicate by order_id
          const seenOrderIds = new Set();
          orders = (Array.isArray(data) ? data : [])
            .filter(r => {
              const oid = r.order_id;
              if (seenOrderIds.has(oid)) {
                console.log(`[rider-orders] ⚠️ Skipping duplicate order_id: ${oid}`);
                return false;
              }
              seenOrderIds.add(oid);
              return true;
            })
            .map(r => ({
              id: r.order_id,
              orderNo: r.order_no || String(r.order_id || ''),
              itemId: r.item_id,
              pickupLocation: r.pickup_location || '',
              deliveryAddress: r.delivery_address || '',
              customerName: r.full_name || '',
              customerPhone: r.phone || '',
              fee: toPeso(r.shipping_fee || 0),
              shipping: Number(r.shipping_fee || 0),
              status: 'delivered'
            }));
          
          console.log(`[rider-orders] After dedup: ${orders.length} unique orders`);
        }
      } catch (_) {
        orders = [];
      }
    } else if (status === 'completed') {
      try {
        const res = await fetch(`/api/rider/orders?status=completed&t=${Date.now()}`, { 
          headers: { 'Accept': 'application/json' },
          cache: 'no-store'
        });
        if (res.ok) {
          const data = await res.json();
          console.log(`[rider-orders] API returned ${data.length} items for completed`);
          
          // CRITICAL: Deduplicate by order_id
          const seenOrderIds = new Set();
          orders = (Array.isArray(data) ? data : [])
            .filter(r => {
              const oid = r.order_id;
              if (seenOrderIds.has(oid)) {
                console.log(`[rider-orders] ⚠️ Skipping duplicate order_id: ${oid}`);
                return false;
              }
              seenOrderIds.add(oid);
              return true;
            })
            .map(r => ({
              id: r.order_id,
              orderNo: r.order_no || String(r.order_id || ''),
              itemId: r.item_id,
              pickupLocation: r.pickup_location || '',
              deliveryAddress: r.delivery_address || '',
              customerName: r.full_name || '',
              customerPhone: r.phone || '',
              fee: toPeso(r.shipping_fee || 0),
              shipping: Number(r.shipping_fee || 0),
              status: 'completed'
            }));
          
          console.log(`[rider-orders] After dedup: ${orders.length} unique orders`);
        }
      } catch (_) {
        orders = [];
      }
    } else {
      orders = sampleOrders[status] || [];
    }
  }
  
  if (orders.length === 0) {
    console.log('[rider-orders] No orders found, showing empty state');
    emptyState.style.display = 'flex';
    ordersList.style.display = 'none';
    return;
  }
  
  console.log(`[rider-orders] Processing ${orders.length} total items for display`);
  emptyState.style.display = 'none';
  ordersList.style.display = 'block';
  
  // CRITICAL FIX: Group by order id - MUST create ONE row per unique order_id
  // Multiple items from same order should be combined into ONE row
  const byOrder = new Map();
  orders.forEach(o => {
    const oid = o.id; // This is order_id from API
    if (!byOrder.has(oid)) {
      // First time seeing this order_id - create entry
      byOrder.set(oid, { header: o, items: [] });
      console.log(`[rider-orders] New order ${oid}`);
    }
    // Add item to this order's items array
    byOrder.get(oid).items.push(o);
  });

  console.log(`[rider-orders] ✓ Grouped ${orders.length} items into ${byOrder.size} unique orders`);

  // RENDER: One div per unique order_id (NOT one per item)
  const frag = document.createDocumentFragment();
  let renderedCount = 0;
  Array.from(byOrder.values()).forEach(({ header, items }) => {
    const row = createOrderGroupRow(header, items);
    frag.appendChild(row);
    renderedCount++;
  });
  
  // CRITICAL: Clear the list completely before appending
  ordersList.innerHTML = '';
  ordersList.appendChild(frag);
  console.log(`[rider-orders] ✓ Rendered ${renderedCount} order rows (from ${byOrder.size} unique orders)`);
}

function createOrderGroupRow(header, items) {
  const row = document.createElement('div');
  row.className = `order-row ${header.status}-order`;
  row.dataset.orderId = header.id;
  // overall action: pick the first actionable item for buttons
  const first = items[0] || header;
  let actionButton = '';
  switch (header.status) {
    case 'available':
      actionButton = `<button class="accept-btn" data-order-id="${header.id}" data-item-id="${first.itemId || ''}"><i class="bi bi-check-circle"></i> Accept</button>`;
      break;
    case 'accepted':
      actionButton = `<button class="pickup-btn" data-order-id="${header.id}" data-item-id="${first.itemId || ''}"><i class="bi bi-box-seam"></i> Picked Up</button>`;
      break;
    case 'picked-up':
      actionButton = `<button class="deliver-btn" data-order-id="${header.id}" data-item-id="${first.itemId || ''}"><i class="bi bi-check-circle-fill"></i> Delivered</button>`;
      break;
    case 'delivered':
      actionButton = `<span class="delivered-status"><i class="bi bi-check-circle-fill"></i> Delivered</span>`;
      break;
    case 'completed':
      actionButton = `<span class="completed-status"><i class="bi bi-check-circle-fill"></i> Completed</span>`;
      break;
  }
  const totalItems = items.length;
  // Show shipping once per order (from header)
  const displayedShipping = Number(header.shipping || 0);
  row.innerHTML = `
    <div class="order-id">#${header.orderNo || header.id}</div>
    <div class="pickup-location"><i class="bi bi-geo-alt"></i><span>${header.pickupLocation}</span></div>
    <div class="delivery-address"><i class="bi bi-house"></i><span>${header.deliveryAddress}</span></div>
    <div class="customer-info">
      <div class="customer-name">${header.customerName}</div>
      <div class="customer-phone">${header.customerPhone}</div>
    </div>
    <div class="fee">${toPeso(displayedShipping)} <span style="color:#6b7280;font-size:12px;">(${totalItems} item${totalItems>1?'s':''})</span></div>
    <div class="action" style="display:flex;gap:8px;justify-content:center;align-items:center;">${actionButton}</div>
  `;
  return row;
}

// Create order details modal
function ensureOrderDetailsModal() {
  let el = document.getElementById('riderOrderDetailsModal');
  if (el) return el;
  el = document.createElement('div');
  el.id = 'riderOrderDetailsModal';
  el.setAttribute('hidden','');
  el.innerHTML = `
    <div class="rod-backdrop">
      <div class="rod-dialog" role="dialog" aria-modal="true">
        <div class="rod-head">
          <h3 class="rod-title">Order Details</h3>
          <button type="button" class="rod-close">×</button>
        </div>
        <div class="rod-body">
          <div class="rod-header"></div>
          <div class="rod-items"></div>
        </div>
        <div class="rod-footer">
        </div>
      </div>
    </div>`;
  document.body.appendChild(el);
  const backdrop = el.querySelector('.rod-backdrop');
  if (backdrop) {
    backdrop.addEventListener('click', (e) => { 
      if (e.target === backdrop) el.setAttribute('hidden',''); 
    });
  }
  const close = el.querySelector('.rod-close');
  if (close) close.addEventListener('click', () => el.setAttribute('hidden',''));
  return el;
}

// Open order details modal
async function openOrderDetails(orderId) {
  const modal = ensureOrderDetailsModal();
  const title = modal.querySelector('.rod-title');
  const headerBox = modal.querySelector('.rod-header');
  const itemsBox = modal.querySelector('.rod-items');
  if (headerBox) headerBox.innerHTML = '<div style="padding:16px;color:#666;">Loading…</div>';
  if (itemsBox) itemsBox.innerHTML = '';
  // Store orderId in modal for later use
  modal.dataset.orderId = String(orderId);
  try {
    const res = await fetch(`/api/rider/orders/details?order_id=${encodeURIComponent(String(orderId))}`, { credentials: 'same-origin', cache: 'no-store' });
    const data = await res.json();
    if (!res.ok || !data || data.ok === false) throw new Error(data && data.error || 'Failed to load');
    const h = data.header || {};
    const items = Array.isArray(data.items) ? data.items : [];
    if (title) title.textContent = `Order Details`;
    if (headerBox) headerBox.innerHTML = `
      <div>
        <div style="font-size:11px;color:#a0a0a0;"><strong>Order No:</strong> <span style="font-weight:400;">${h.order_no || h.order_id || ''}</span></div>
      </div>
      <div>
        <div><strong>Customer:</strong> ${(h.full_name||'').toString()}</div>
        <div style="font-size:11px;color:#a0a0a0;margin-top:4px;"><i class="bi bi-telephone"></i> ${(h.phone||'No phone')}</div>
        <div style="font-size:11px;color:#a0a0a0;margin-top:4px;"><i class="bi bi-geo-alt"></i> ${(h.address||'')}</div>
      </div>
      <div>
        <div style="font-size:11px;color:#a0a0a0;"><strong>Date:</strong> <span style="font-weight:400;">${h.created_at ? new Date(h.created_at).toLocaleString() : ''}</span></div>
        <div style="font-size:11px;color:#a0a0a0;margin-top:4px;"><strong>Shipping Fee:</strong> <span style="font-weight:400;">₱${Number(h.shipping||0).toLocaleString(undefined,{minimumFractionDigits:2,maximumFractionDigits:2})}</span></div>
      </div>`;
    if (itemsBox) itemsBox.innerHTML = items.map(it => {
      const hasProof = it.proof_of_delivery_url && it.proof_of_delivery_url.trim() !== '';
      const isDelivered = (it.status || '').toLowerCase() === 'delivered';
      return `
      <div class="rod-item">
        <div class="rod-item-content">
          <img src="${it.image_url || ''}" alt="${(it.product_name||'').toString().replace(/"/g, '&quot;')}">
          <div class="rod-item-info">
            <div class="rod-item-name">${(it.product_name||'').toString()}</div>
            <div class="rod-item-meta">Item #${it.item_id} · Status: <span style="font-weight:600;color:#6366f1;">${(it.status||'').toString()}</span></div>
            ${it.variant ? `<div class="rod-variant">Variant: ${it.variant}</div>` : ''}
          </div>
          <div class="rod-item-qty">Qty: <b>${Number(it.qty||0)}</b></div>
          <div class="rod-item-price">₱${Number((it.price||0) * (it.qty||0)).toLocaleString(undefined,{minimumFractionDigits:2,maximumFractionDigits:2})}</div>
        </div>
        ${isDelivered ? `
        <div class="rod-proof-section">
          <div class="rod-proof-title">Proof of Delivery</div>
          ${hasProof ? `
          <div class="rod-proof-uploaded">
            <img src="${it.proof_of_delivery_url}" alt="Proof of Delivery" onclick="window.open('${it.proof_of_delivery_url}', '_blank')">
            <div style="flex:1;">
              <div class="rod-proof-status"><i class="bi bi-check-circle-fill"></i> Proof uploaded</div>
              <button type="button" class="btn-upload-proof" data-item-id="${it.item_id}" style="border:1px solid rgba(59,130,246,0.6);background:rgba(59,130,246,0.1);color:rgba(59,130,246,0.9);padding:6px 12px;border-radius:6px;font-size:12px;font-weight:600;cursor:pointer;">Change Image</button>
            </div>
          </div>
          ` : `
          <div class="rod-proof-form">
            <form class="proof-upload-form" data-item-id="${it.item_id}">
              <input type="file" name="proof_image" accept="image/*" required>
              <button type="submit">Upload Proof</button>
            </form>
          </div>
          `}
        </div>
        ` : ''}
      </div>
    `;
    }).join('');
    
    // Add chat buttons to footer
    const footerBox = modal.querySelector('.rod-footer');
    if (footerBox) {
      // Get unique seller IDs from items
      const sellerIds = [...new Set(items.map(it => it.seller_id).filter(Boolean))];
      const firstSellerId = sellerIds[0] || null;
      
      // Determine overall status from items
      const allStatuses = items.map(i => (i.status || '').toLowerCase());
      let overall = '';
      if (allStatuses.some(s => s === 'picked-up')) {
        overall = 'picked-up';
      } else if (allStatuses.some(s => s === 'accepted')) {
        overall = 'accepted';
      } else if (allStatuses.some(s => s === 'delivered')) {
        overall = 'delivered';
      } else if (allStatuses.some(s => s === 'ready')) {
        overall = 'ready';
      }
      
      // Chat with Buyer: only show when picked-up (in transit)
      const showBuyerChat = overall === 'picked-up';
      
      // Chat with Seller: show when accepted or picked-up
      const showSellerChat = firstSellerId && (overall === 'accepted' || overall === 'picked-up');
      
      footerBox.innerHTML = `
        <div style="display:flex;gap:12px;width:100%;align-items:center;flex-wrap:wrap;">
          ${showBuyerChat ? `
          <button type="button" class="btn-chat-buyer" data-order-id="${h.order_id || ''}" data-buyer-name="${(h.full_name || 'Buyer').toString().replace(/"/g, '&quot;')}">
            <i class="bi bi-chat-dots"></i> Chat with Buyer
          </button>` : ''}
          ${showSellerChat ? `
          <button type="button" class="btn-chat-seller" data-order-id="${h.order_id || ''}">
            <i class="bi bi-shop"></i> Chat with Seller
          </button>` : ''}
        </div>
      `;
      
      // Add click handlers
      setTimeout(() => {
        const buyerBtn = footerBox.querySelector('.btn-chat-buyer');
        if (buyerBtn) {
          buyerBtn.onclick = function(e) {
            e.preventDefault();
            e.stopPropagation();
            const orderId = this.getAttribute('data-order-id');
            const buyerName = this.getAttribute('data-buyer-name');
            if (orderId) {
              modal.setAttribute('hidden', '');
              openChatWithBuyer(orderId, buyerName);
            }
          };
        }
        
        const sellerBtn = footerBox.querySelector('.btn-chat-seller');
        if (sellerBtn) {
          sellerBtn.onclick = function(e) {
            e.preventDefault();
            e.stopPropagation();
            const orderId = this.getAttribute('data-order-id');
            if (orderId) {
              modal.setAttribute('hidden', '');
              openChatWithSeller(orderId);
            }
          };
        }
      }, 100);
    }
    
    // Add proof of delivery upload handlers
    setTimeout(() => {
      // Handle upload forms
      const uploadForms = modal.querySelectorAll('.proof-upload-form');
      uploadForms.forEach(form => {
        form.addEventListener('submit', async function(e) {
          e.preventDefault();
          const itemId = this.getAttribute('data-item-id');
          const fileInput = this.querySelector('input[type="file"]');
          const submitBtn = this.querySelector('button[type="submit"]');
          
          if (!fileInput.files || fileInput.files.length === 0) {
            showNotification('Please select an image file.', 'info');
            return;
          }
          
          const formData = new FormData();
          formData.append('item_id', itemId);
          formData.append('proof_image', fileInput.files[0]);
          
          const originalText = submitBtn.textContent;
          submitBtn.disabled = true;
          submitBtn.textContent = 'Uploading...';
          
          try {
            const res = await fetch('/api/rider/orders/upload-proof', {
              method: 'POST',
              body: formData,
              credentials: 'same-origin'
            });
            const data = await res.json();
            
            if (res.ok && data.ok) {
              showNotification('Proof of delivery uploaded successfully!', 'success');
              // Reload order details to show the uploaded image
              const currentOrderId = modal.dataset.orderId;
              if (currentOrderId) {
                await openOrderDetails(currentOrderId);
              }
            } else {
              showNotification(data.error || 'Failed to upload proof of delivery.', 'info');
            }
          } catch (error) {
            console.error('[rider_orders] Upload proof error:', error);
            showNotification('Failed to upload proof of delivery.', 'info');
          } finally {
            submitBtn.disabled = false;
            submitBtn.textContent = originalText;
          }
        });
      });
      
      // Handle "Change Image" buttons
      const changeImageBtns = modal.querySelectorAll('.btn-upload-proof');
      changeImageBtns.forEach(btn => {
        btn.addEventListener('click', function() {
          const itemId = this.getAttribute('data-item-id');
          const itemContainer = this.closest('.rod-item');
          if (itemContainer) {
            // Create upload form container
            const proofFormContainer = document.createElement('div');
            proofFormContainer.className = 'rod-proof-form';
            const uploadForm = document.createElement('form');
            uploadForm.className = 'proof-upload-form';
            uploadForm.setAttribute('data-item-id', itemId);
            uploadForm.innerHTML = `
              <input type="file" name="proof_image" accept="image/*" required>
              <button type="submit">Upload New Image</button>
            `;
            proofFormContainer.appendChild(uploadForm);
            
            // Replace the current proof display with upload form
            const proofSection = itemContainer.querySelector('.rod-proof-section');
            if (proofSection) {
              const proofContent = proofSection.querySelector('.rod-proof-uploaded');
              if (proofContent) {
                proofContent.replaceWith(proofFormContainer);
              } else {
                const existingForm = proofSection.querySelector('.rod-proof-form');
                if (existingForm) {
                  existingForm.replaceWith(proofFormContainer);
                } else {
                  proofSection.appendChild(proofFormContainer);
                }
              }
              
              // Add form submit handler
              uploadForm.addEventListener('submit', async function(e) {
                e.preventDefault();
                const fileInput = this.querySelector('input[type="file"]');
                const submitBtn = this.querySelector('button[type="submit"]');
                
                if (!fileInput.files || fileInput.files.length === 0) {
                  showNotification('Please select an image file.', 'info');
                  return;
                }
                
                const formData = new FormData();
                formData.append('item_id', itemId);
                formData.append('proof_image', fileInput.files[0]);
                
                const originalText = submitBtn.textContent;
                submitBtn.disabled = true;
                submitBtn.textContent = 'Uploading...';
                
                try {
                  const res = await fetch('/api/rider/orders/upload-proof', {
                    method: 'POST',
                    body: formData,
                    credentials: 'same-origin'
                  });
                  const data = await res.json();
                  
                  if (res.ok && data.ok) {
                    showNotification('Proof of delivery updated successfully!', 'success');
                    // Reload order details
                    const currentOrderId = modal.dataset.orderId;
                    if (currentOrderId) {
                      await openOrderDetails(currentOrderId);
                    }
                  } else {
                    showNotification(data.error || 'Failed to update proof of delivery.', 'info');
                  }
                } catch (error) {
                  console.error('[rider_orders] Upload proof error:', error);
                  showNotification('Failed to update proof of delivery.', 'info');
                } finally {
                  submitBtn.disabled = false;
                  submitBtn.textContent = originalText;
                }
              });
            }
          }
        });
      });
    }, 150);
    
    modal.removeAttribute('hidden');
  } catch (e) {
    console.error('[rider_orders] Failed to load order details:', e);
    const errorMsg = e.message || 'Failed to load order details.';
    showNotification(errorMsg, 'info');
    modal.setAttribute('hidden', '');
  }
}

// Function to open chat with buyer
async function openChatWithBuyer(orderId, buyerName) {
  const chatWindow = document.getElementById('chatWindow');
  const conversationList = document.getElementById('conversationList');
  if (!chatWindow || !conversationList) {
    alert('Chat window not available');
    return;
  }
  
  // Open chat window first
  chatWindow.classList.add('active');
  
  // Refresh both buyer and seller threads to show unified list
  if (typeof fetchRiderThreads === 'function') {
    await fetchRiderThreads();
  }
  if (typeof fetchRiderSellerThreads === 'function') {
    await fetchRiderSellerThreads();
  }
  
  // Wait a bit for DOM to update, then open conversation using the correct function
  setTimeout(() => {
    if (typeof openBuyerConversation === 'function') {
      // Use the rider-side buyer conversation function with orderId and buyerName
      openBuyerConversation(orderId, buyerName);
    } else {
      console.error('openBuyerConversation function not found');
      alert('Chat functionality not loaded yet. Please refresh the page.');
    }
  }, 100);
}

// Function to open chat with seller
async function openChatWithSeller(orderId) {
  const chatWindow = document.getElementById('chatWindow');
  if (!chatWindow) {
    alert('Chat window not available');
    return;
  }
  
  // Open chat window first
  chatWindow.classList.add('active');
  
  // Refresh both buyer and seller threads to show unified list
  if (typeof fetchRiderThreads === 'function') {
    await fetchRiderThreads();
  }
  if (typeof fetchRiderSellerThreads === 'function') {
    await fetchRiderSellerThreads();
  }
  
  // Wait a bit for DOM to update, then open conversation
  setTimeout(() => {
    if (typeof openConversationByOrder === 'function') {
      openConversationByOrder(orderId);
    } else {
      console.error('openConversationByOrder function not found');
      alert('Chat functionality not loaded yet. Please refresh the page.');
    }
  }, 100);
}

// Delegate button actions and row clicks
document.addEventListener('click', function(e) {
  // Check if clicking on action buttons first
  const a = e.target.closest('.accept-btn');
  if (a) {
    e.stopPropagation();
    const oid = a.getAttribute('data-order-id') || (a.closest('.order-row') && a.closest('.order-row').getAttribute('data-order-id'));
    if (oid) { acceptOrderBulk(oid); return; }
    const id = a.getAttribute('data-item-id');
    if (id) { acceptOrder(id); }
    return;
  }
  const p = e.target.closest('.pickup-btn');
  if (p) {
    e.stopPropagation();
    const oid = p.getAttribute('data-order-id') || (p.closest('.order-row') && p.closest('.order-row').getAttribute('data-order-id'));
    if (oid) { markPickedUpBulk(oid); return; }
    const id = p.getAttribute('data-item-id');
    if (id) markPickedUp(id);
    return;
  }
  const d = e.target.closest('.deliver-btn');
  if (d) {
    e.stopPropagation();
    const oid = d.getAttribute('data-order-id') || (d.closest('.order-row') && d.closest('.order-row').getAttribute('data-order-id'));
    if (oid) { markDeliveredBulk(oid); return; }
    const id = d.getAttribute('data-item-id');
    if (id) markDelivered(id);
    return;
  }
  
  // If not clicking on buttons, check if clicking on order row
  const row = e.target.closest('.order-row');
  if (row && !e.target.closest('button') && !e.target.closest('.action')) {
    const oid = row.getAttribute('data-order-id');
    if (oid) openOrderDetails(oid);
    return;
  }
});

// ... (rest of the code remains the same)

async function acceptOrderBulk(orderId) {
  if (!orderId) return;
  const confirmed = await confirm('Are you sure you want to accept this order?');
  if (!confirmed) return;
  try {
    const res = await fetch('/api/rider/orders/accept-bulk', {
      method: 'POST',
      headers: { 'Accept': 'application/json', 'Content-Type': 'application/json' },
      credentials: 'same-origin',
      body: JSON.stringify({ order_id: Number(orderId) })
    });
    const text = await res.text();
    let data = {};
    try { data = JSON.parse(text); } catch (_) {}
    if (!res.ok || !data.ok) throw new Error((data && data.error) || text || 'Failed to accept');

    showNotification('Order accepted successfully!', 'success');
    updateRiderStatus('busy');
    // Switch to My Orders (accepted)
    document.querySelectorAll('.order-tabs .tab').forEach(t => t.classList.remove('is-active'));
    const myTab = document.querySelector('.order-tabs .tab[data-status="accepted"]');
    if (myTab) myTab.classList.add('is-active');
    currentStatus = 'accepted';
    await loadOrders('accepted');
  } catch (e) {
    console.error('[rider_orders] bulk accept failed:', e);
    showNotification(String(e && e.message || 'Failed to accept order.'), 'info');
  }
}

// Bulk: mark all accepted items for this order as picked up
async function markPickedUpBulk(orderId) {
  if (!orderId) return;
  const confirmed = await confirm('Mark all accepted items for this order as picked up?');
  if (!confirmed) return;
  try {
    const res = await fetch('/api/rider/orders/pickup-bulk', {
      method: 'POST',
      headers: { 'Accept': 'application/json', 'Content-Type': 'application/json' },
      credentials: 'same-origin',
      body: JSON.stringify({ order_id: Number(orderId) })
    });
    const text = await res.text();
    let data = {}; try { data = JSON.parse(text); } catch (_) {}
    if (!res.ok || !data.ok) throw new Error((data && data.error) || text || 'Failed to update');

    // Close order details modal if open
    const modal = document.getElementById('riderOrderDetailsModal');
    if (modal) modal.setAttribute('hidden', '');

    showNotification('Order marked as picked up!', 'success');
    document.querySelectorAll('.order-tabs .tab').forEach(t => t.classList.remove('is-active'));
    const tab = document.querySelector('.order-tabs .tab[data-status="picked-up"]');
    if (tab) tab.classList.add('is-active');
    currentStatus = 'picked-up';
    await loadOrders('picked-up');
  } catch (e) {
    console.error('[rider_orders] bulk pickup failed:', e);
    showNotification(String(e && e.message || 'Failed to mark picked up.'), 'info');
  }
}

async function markPickedUp(itemId) {
  if (!itemId) return;
  const confirmed = await confirm('Mark this order as picked up?');
  if (!confirmed) return;
  try {
    const res = await fetch('/api/rider/orders/pickup', {
      method: 'POST',
      headers: { 'Accept': 'application/json', 'Content-Type': 'application/json' },
      credentials: 'same-origin',
      body: JSON.stringify({ item_id: Number(itemId) })
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok || !data.ok) throw new Error(data.error || 'Failed to pickup');
    
    // Close order details modal if open
    const modal = document.getElementById('riderOrderDetailsModal');
    if (modal) modal.setAttribute('hidden', '');
    
    showNotification('Order picked up successfully!', 'success');
    // Switch to Picked Up tab
    document.querySelectorAll('.order-tabs .tab').forEach(t => t.classList.remove('is-active'));
    const tab = document.querySelector('.order-tabs .tab[data-status="picked-up"]');
    if (tab) tab.classList.add('is-active');
    currentStatus = 'picked-up';
    await loadOrders('picked-up');
  } catch (e) {
    console.error('[rider_orders] pickup failed:', e);
    showNotification('Failed to mark picked up.', 'info');
  }
}

async function markDelivered(itemId) {
  if (!itemId) return;
  const confirmed = await confirm('Mark this order as delivered?');
  if (!confirmed) return;
  try {
    const res = await fetch('/api/rider/orders/deliver', {
      method: 'POST',
      headers: { 'Accept': 'application/json', 'Content-Type': 'application/json' },
      credentials: 'same-origin',
      body: JSON.stringify({ item_id: Number(itemId) })
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok || !data.ok) throw new Error(data.error || 'Failed to deliver');
    showNotification('Order delivered successfully!', 'success');
    // Switch to Delivered tab
    document.querySelectorAll('.order-tabs .tab').forEach(t => t.classList.remove('is-active'));
    const tab = document.querySelector('.order-tabs .tab[data-status="delivered"]');
    if (tab) tab.classList.add('is-active');
    currentStatus = 'delivered';
    await loadOrders('delivered');
    // Optionally update rider status if no active orders; left to backend/integration
  } catch (e) {
    console.error('[rider_orders] deliver failed:', e);
    showNotification('Failed to mark delivered.', 'info');
  }
}

function updateRiderStatus(status) {
  const statusIndicator = document.querySelector('.status-indicator');
  const statusText = document.querySelector('.status-text');
  
  statusIndicator.className = `status-indicator ${status}`;
  
  switch(status) {
    case 'online':
      statusText.textContent = 'Available';
      break;
    case 'busy':
      statusText.textContent = 'Busy';
      break;
    case 'offline':
      statusText.textContent = 'Offline';
      break;
  }
}

function filterOrders(searchTerm) {
  const orderRows = document.querySelectorAll('.order-row');
  const term = searchTerm.toLowerCase();
  
  orderRows.forEach(row => {
    const orderId = row.querySelector('.order-id').textContent.toLowerCase();
    const customerName = row.querySelector('.customer-name').textContent.toLowerCase();
    const pickupLocation = row.querySelector('.pickup-location span').textContent.toLowerCase();
    const deliveryAddress = row.querySelector('.delivery-address span').textContent.toLowerCase();
    
    const matches = orderId.includes(term) || 
                   customerName.includes(term) || 
                   pickupLocation.includes(term) || 
                   deliveryAddress.includes(term);
    
    row.style.display = matches ? 'grid' : 'none';
  });
}

function showNotification(message, type = 'info') {
  // Remove existing notification
  const existing = document.querySelector('.rider-notification-modal');
  if (existing) existing.remove();
  const existingBackdrop = document.querySelector('.rider-notification-backdrop');
  if (existingBackdrop) existingBackdrop.remove();

  // Create backdrop
  const backdrop = document.createElement('div');
  backdrop.className = 'rider-notification-backdrop';
  backdrop.style.cssText = `
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    background: rgba(0, 0, 0, 0.5);
    backdrop-filter: blur(4px);
    -webkit-backdrop-filter: blur(4px);
    z-index: 9998;
    animation: fadeIn 0.2s ease;
  `;
  document.body.appendChild(backdrop);

  // Create notification element
  const notification = document.createElement('div');
  notification.className = `rider-notification-modal`;
  notification.innerHTML = `
    <div class="rider-notification-content">
      <i class="bi bi-${type === 'success' ? 'check-circle-fill' : 'info-circle-fill'}"></i>
      <div class="rider-notification-message">${message}</div>
    </div>
  `;
  
  notification.style.cssText = `
    position: fixed;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    background: rgba(30, 30, 35, 0.4);
    backdrop-filter: blur(20px);
    -webkit-backdrop-filter: blur(20px);
    border: 1px solid rgba(255, 255, 255, 0.2);
    color: white;
    padding: 24px 32px;
    border-radius: 16px;
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3), inset 0 1px 1px rgba(255, 255, 255, 0.1);
    z-index: 9999;
    animation: popIn 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    text-align: center;
    min-width: 300px;
    max-width: 500px;
  `;
  
  document.body.appendChild(notification);
  
  // Remove after 3 seconds
  setTimeout(() => {
    notification.style.animation = 'popOut 0.3s cubic-bezier(0.4, 0, 0.2, 1)';
    backdrop.style.animation = 'fadeOut 0.3s ease';
    setTimeout(() => {
      notification.remove();
      backdrop.remove();
    }, 300);
  }, 3000);
}

// Add CSS animations
const style = document.createElement('style');
style.textContent = `
  @keyframes popIn {
    from {
      transform: translate(-50%, -50%) scale(0.8);
      opacity: 0;
    }
    to {
      transform: translate(-50%, -50%) scale(1);
      opacity: 1;
    }
  }
  
  @keyframes popOut {
    from {
      transform: translate(-50%, -50%) scale(1);
      opacity: 1;
    }
    to {
      transform: translate(-50%, -50%) scale(0.8);
      opacity: 0;
    }
  }
  
  @keyframes fadeIn {
    from { opacity: 0; }
    to { opacity: 1; }
  }
  
  @keyframes fadeOut {
    from { opacity: 1; }
    to { opacity: 0; }
  }
  
  .rider-notification-content {
    display: flex;
    align-items: center;
    gap: 8px;
    font-weight: 500;
  }
  
  .rider-notification-content i {
    font-size: 20px;
    flex-shrink: 0;
  }
  
  .rider-notification-message {
    font-size: 16px;
    font-weight: 600;
    letter-spacing: 0.3px;
  }
  
  .delivered-status {
    color: #059669;
    font-size: 12px;
    font-weight: 600;
    display: flex;
    align-items: center;
    gap: 6px;
  }
  
  .completed-status {
    color: #6b7280;
    font-size: 12px;
    font-weight: 600;
    display: flex;
    align-items: center;
    gap: 6px;
  }
`;
document.head.appendChild(style);
