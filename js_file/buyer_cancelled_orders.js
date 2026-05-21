document.addEventListener('DOMContentLoaded', async function () {
  const container = document.getElementById('cancelled-orders');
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

  const renderEmpty = (msg = 'No cancelled orders yet.') => {
    container.innerHTML = `<div class="order-empty">${msg}</div>`;
  };

  async function fetchCancelled() {
    try {
      const res = await fetch('/api/buyer/orders/cancelled');
      if (!res.ok) { renderEmpty('Failed to load cancelled orders.'); return; }
      const data = await res.json();
      if (!Array.isArray(data) || data.length === 0) { renderEmpty(); return; }

      const toPeso = (n) => `₱${Number(n || 0).toFixed(2)}`;

      const html = data.map(order => {
        // Group items by seller
        const itemsBySeller = {};
        (order.items || []).forEach(it => {
          const sellerId = it.seller_id || 0;
          const sellerName = it.seller_name || 'Unknown Seller';
          if (!itemsBySeller[sellerId]) {
            itemsBySeller[sellerId] = { name: sellerName, items: [], order_id: `${order.order_id}_${sellerId}` };
          }
          itemsBySeller[sellerId].items.push(it);
        });

        // Create separate order cards for each seller
        const sellers = Object.values(itemsBySeller).map(seller => {
          const currentSellerId = seller.items[0]?.seller_id || 0;
          const sellerTotal = seller.items.reduce((sum, item) => sum + (item.price * item.qty), 0) + 50;

          const itemsHtml = seller.items.map(it => `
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

          return `
            <section class="order-card" data-order-id="${seller.order_id}">
              <header class="order-head">
                <div class="oh-left">
                  <div class="oh-code">Order No: <strong>${seller.order_id}</strong></div>
                  <div class="oh-seller">Seller: <strong>${seller.name}</strong></div>
                </div>
                <div class="oh-right">
                  <span class="oh-status">Cancelled</span>
                  <span class="oh-total">Total: <strong>${toPeso(sellerTotal)}</strong></span>
                </div>
              </header>
              <div class="order-items">${itemsHtml}</div>
              <div class="order-actions">
                <button type="button" class="btn-view" data-view-order="${seller.order_id}">View Details</button>
              </div>
            </section>
          `;
        }).join('');

        return sellers;
      }).flat().join('');

      container.innerHTML = html;
    } catch (e) {
      renderEmpty('Error loading cancelled orders.');
    }
  }

  async function showOrderDetails(orderId) {
    if (!modalBody || !modalFooter) return;
    modalBody.innerHTML = '<div class="loading">Loading…</div>';
    modalFooter.innerHTML = '';
    openModal();

    try {
      const [originalOrderId, sellerId] = orderId.split('_');
      const res = await fetch(`/api/buyer/orders/details?order_id=${encodeURIComponent(originalOrderId)}&seller_id=${encodeURIComponent(sellerId || '')}`);
      const data = await res.json();
      if (!res.ok || data.error) {
        modalBody.innerHTML = `<div class="error">${data.error || 'Failed to load order details.'}</div>`;
        return;
      }

      const toPeso = (n) => `₱${Number(n || 0).toFixed(2)}`;
      const sellerItems = (data.items || []).filter(it => String(it.seller_id || 0) === sellerId);
      const sellerSubtotal = sellerItems.reduce((sum, item) => sum + (item.price * item.qty), 0);
      const sellerShipping = 50;
      const sellerTotal = sellerSubtotal + sellerShipping;

      const items = sellerItems.map(it => `
        <div class="mdi-item">
          <div class="mdi-thumb"><img src="${it.image_url || ''}" alt="${(it.product_name || '').replace(/"/g, '&quot;')}"/></div>
          <div class="mdi-info">
            <div class="mdi-name">${it.product_name}</div>
            <div class="mdi-meta">Qty: ${it.qty} • Price: ${toPeso(it.price)}</div>
            ${it.variant ? `<div class="mdi-variant">Variant: ${it.variant}</div>` : ''}
          </div>
        </div>
      `).join('');

      const sellerName = sellerItems.length > 0 ? sellerItems[0].seller_name || 'Unknown Seller' : 'Unknown Seller';

      modalBody.innerHTML = `
        <div class="mdi-head">
          <div><strong>Order No:</strong> ${orderId}</div>
          <div><strong>Seller:</strong> ${sellerName}</div>
          <div><strong>Status:</strong> Cancelled</div>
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

  container.addEventListener('click', (e) => {
    const btn = e.target.closest('[data-view-order]');
    if (btn) {
      const orderId = btn.getAttribute('data-view-order');
      if (orderId) showOrderDetails(orderId);
    }
  });

  fetchCancelled();
});
