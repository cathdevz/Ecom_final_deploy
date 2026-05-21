// Super Admin Product Approvals Page - Connected to backend
let currentStatus = 'all';
let currentPage = 1;
let paginationData = null;
const basePath = (window.location.pathname.startsWith('/super-admin')) ? '/super-admin' : '';

// Client-side cache for product data
const cache = {
  data: new Map(),
  get(key) {
    const item = this.data.get(key);
    if (item && Date.now() - item.timestamp < 300000) { // 5 minutes cache
      return item.data;
    }
    return null;
  },
  set(key, data) {
    this.data.set(key, {
      data: data,
      timestamp: Date.now()
    });
  },
  clear() {
    this.data.clear();
  }
};

document.addEventListener('DOMContentLoaded', function() {
  setupEventListeners();
  loadData('all');
});

function setupEventListeners() {
  // Tab switching
  const tabs = document.querySelectorAll('.tab');
  tabs.forEach(tab => {
    tab.addEventListener('click', function() {
      const status = this.dataset.status;
      // Update active tab
      tabs.forEach(t => t.classList.remove('is-active'));
      this.classList.add('is-active');
      // Load data for selected tab
      currentStatus = status;
      currentPage = 1; // Reset to first page when switching tabs
      loadData(status);
    });
  });
}

function delay(ms) { return new Promise(res => setTimeout(res, ms)); }

async function loadData(status, page = 1) {
  const tableBody = document.getElementById('product-table-body');
  const emptyStateEl = document.getElementById('emptyState');
  if (!tableBody) return;

  // Show loading state
  tableBody.innerHTML = '<div class="loading-state"><div class="loading-spinner"></div>Loading products...</div>';
  if (emptyStateEl) emptyStateEl.style.display = 'none';

  const cacheKey = `${status}_page_${page}`;
  
  // Try to get data from cache first
  const cachedData = cache.get(cacheKey);
  if (cachedData) {
    renderProducts(cachedData);
    return;
  }

  try {
    const res = await fetch(`${basePath}/api/products/list?status=${encodeURIComponent(status)}&page=${page}&limit=50`, { credentials: 'same-origin' });
    if (res.status === 401) {
      window.location = `${basePath}/login`;
      return;
    }
    if (!res.ok) throw new Error('Failed to fetch products');
    const data = await res.json();
    const items = Array.isArray(data.items) ? data.items : [];
    paginationData = data.pagination || null;

    // Cache the response
    cache.set(cacheKey, data);

    renderProducts(data);
  } catch (e) {
    console.error(e);
    if (emptyStateEl) emptyStateEl.style.display = 'flex';
    tableBody.innerHTML = '<div style="text-align: center; padding: 20px; color: #ff4444;">Error loading products</div>';
  }
}

function renderProducts(data) {
  const tableBody = document.getElementById('product-table-body');
  const emptyStateEl = document.getElementById('emptyState');
  const items = Array.isArray(data.items) ? data.items : [];

  // Toggle built-in empty state visibility
  if (emptyStateEl) emptyStateEl.style.display = items.length === 0 ? 'flex' : 'none';

  if (items.length === 0) {
    tableBody.innerHTML = '';
    return;
  }

  tableBody.innerHTML = '';
  items.forEach(p => {
    const mapped = mapProduct(p);
    const row = createTableRow(mapped);
    tableBody.appendChild(row);
  });

  // Render pagination controls
  renderPagination(data.pagination);
}

function renderPagination(pagination) {
  if (!pagination || pagination.pages <= 1) return;

  const tableContainer = document.querySelector('.seller-table-container');
  let paginationContainer = document.getElementById('pagination-container');
  
  if (!paginationContainer) {
    paginationContainer = document.createElement('div');
    paginationContainer.id = 'pagination-container';
    paginationContainer.style.cssText = 'display: flex; justify-content: center; align-items: center; gap: 10px; margin-top: 20px; padding: 15px;';
    tableContainer.appendChild(paginationContainer);
  }

  const { page, pages, total } = pagination;
  
  let paginationHTML = `
    <div style="color: #fff; font-size: 14px; margin-right: 15px;">
      Showing ${((page - 1) * 50) + 1}-${Math.min(page * 50, total)} of ${total} products
    </div>
    <button onclick="goToPage(${page - 1})" ${page === 1 ? 'disabled' : ''} 
            style="padding: 8px 12px; border: 1px solid #444; background: #333; color: #fff; cursor: ${page === 1 ? 'not-allowed' : 'pointer'}; border-radius: 4px;">
      Previous
    </button>
  `;

  // Show page numbers around current page
  const startPage = Math.max(1, page - 2);
  const endPage = Math.min(pages, page + 2);
  
  if (startPage > 1) {
    paginationHTML += `<button onclick="goToPage(1)" style="padding: 8px 12px; border: 1px solid #444; background: #333; color: #fff; cursor: pointer; border-radius: 4px;">1</button>`;
    if (startPage > 2) {
      paginationHTML += `<span style="color: #fff;">...</span>`;
    }
  }

  for (let i = startPage; i <= endPage; i++) {
    paginationHTML += `
      <button onclick="goToPage(${i})" ${i === page ? 'disabled' : ''} 
              style="padding: 8px 12px; border: 1px solid #444; background: ${i === page ? '#555' : '#333'}; color: #fff; cursor: ${i === page ? 'not-allowed' : 'pointer'}; border-radius: 4px;">
        ${i}
      </button>
    `;
  }

  if (endPage < pages) {
    if (endPage < pages - 1) {
      paginationHTML += `<span style="color: #fff;">...</span>`;
    }
    paginationHTML += `<button onclick="goToPage(${pages})" style="padding: 8px 12px; border: 1px solid #444; background: #333; color: #fff; cursor: pointer; border-radius: 4px;">${pages}</button>`;
  }

  paginationHTML += `
    <button onclick="goToPage(${page + 1})" ${page === pages ? 'disabled' : ''} 
            style="padding: 8px 12px; border: 1px solid #444; background: #333; color: #fff; cursor: ${page === pages ? 'not-allowed' : 'pointer'}; border-radius: 4px;">
      Next
    </button>
  `;

  paginationContainer.innerHTML = paginationHTML;
}

function goToPage(page) {
  if (page < 1 || (paginationData && page > paginationData.pages)) return;
  currentPage = page;
  loadData(currentStatus, page);
}

function mapProduct(p) {
  return {
    id: p.product_id,
    name: p.product_name,
    seller: p.store_name || p.owner_name || 'Seller',
    category: p.category || '-',
    price: p.price,
    submissionDate: p.created_at,
    status: p.status === 'live' ? 'approved' : p.status,
    image: p.primary_image || p.image_url || null
  };
}

function createTableRow(item) {
  const row = document.createElement('div');
  row.className = 'seller-row';
  row.dataset.id = item.id;

  const statusClass = `status-${item.status}`;
  const statusText = item.status.charAt(0).toUpperCase() + item.status.slice(1);

  // Create image HTML if available
  const imageHtml = item.image
    ? `<img src="${item.image}" alt="Product" style="width: 50px; height: 50px; object-fit: cover; border-radius: 4px; border: 1px solid rgba(255,255,255,0.1);" />`
    : '<span style="color: #888; font-size: 12px;">No image</span>';

  row.innerHTML = `
    <div>${imageHtml}</div>
    <div>${item.name}</div>
    <div>${item.seller}</div>
    <div>${item.category}</div>
    <div>${item.price}</div>
    <div>${item.submissionDate}</div>
    <div><span class="status-badge ${statusClass}">${statusText}</span></div>
    <div>
      <div class="vertical-buttons">
        <button class="btn-view" onclick="viewProduct('${item.id}')">VIEW</button>
      </div>
    </div>
  `;

  return row;
}

async function approveProduct(id) {
  const __start = Date.now();
  try {
    setProductActionLoading(id, 'approve', true);
    const res = await fetch(`${basePath}/api/products/approve`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ product_id: id })
    });
    if (!res.ok) throw new Error('Approve failed');
    const data = await res.json().catch(() => ({}));
    if (data && data.ok) {
      if (typeof data.email_sent !== 'undefined') {
        if (data.email_sent) {
          console.log('Approval email sent successfully.');
        } else {
          alert('Product approved. Note: Email notification could not be sent.');
        }
      }
    }
    // Clear cache and reload current page
    cache.clear();
    loadData(currentStatus, currentPage);
    // Close detail modal if open
    const dm = document.getElementById('detailModal');
    if (dm && dm.style.display === 'block') {
      closeDetailModal();
    }
  } catch (e) {
    console.error(e);
    alert('Failed to approve product');
  } finally {
    const __elapsed = Date.now() - __start;
    if (__elapsed < 2000) await delay(2000 - __elapsed);
    setProductActionLoading(id, 'approve', false);
  }
  closeThreeDots(id);
}

async function rejectProduct(id) {
  const __start = Date.now();
  try {
    setProductActionLoading(id, 'reject', true);
    const res = await fetch(`${basePath}/api/products/reject`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ product_id: id })
    });
    if (!res.ok) throw new Error('Reject failed');
    const data = await res.json().catch(() => ({}));
    if (data && data.ok) {
      if (typeof data.email_sent !== 'undefined') {
        if (data.email_sent) {
          console.log('Rejection email sent successfully.');
        } else {
          alert('Product rejected. Note: Email notification could not be sent.');
        }
      }
    }
    // Clear cache and reload current page
    cache.clear();
    loadData(currentStatus, currentPage);
    // Close detail modal if open
    const dm = document.getElementById('detailModal');
    if (dm && dm.style.display === 'block') {
      closeDetailModal();
    }
  } catch (e) {
    console.error(e);
    alert('Failed to reject product');
  } finally {
    const __elapsed = Date.now() - __start;
    if (__elapsed < 2000) await delay(2000 - __elapsed);
    setProductActionLoading(id, 'reject', false);
  }
  closeThreeDots(id);
}

// View product details (simplified)
async function viewProduct(productId) {
  const row = document.querySelector(`.seller-row[data-id='${productId}']`);
  const modalBody = document.getElementById('modal-body');
  const fallbackName = row ? row.children[0].innerText : 'Product';
  const fallbackSeller = row ? row.children[1].innerText : '';
  modalBody.innerHTML = `
    <div style="text-align: center; margin-bottom: 16px;">
      <h3 style="margin: 10px 0 5px 0; color: #fff;">${fallbackName}</h3>
      <p style="margin: 0; color: #fff; font-size: 14px;">${fallbackSeller}</p>
    </div>
    <div class="product-info-grid">
      <div class="info-group"><div class="info-label">Loading…</div><div class="info-value"></div></div>
    </div>
  `;
  const detailModal = document.getElementById('detailModal');
  detailModal.style.display = 'block';

  try {
    const res = await fetch(`${basePath}/api/products/detail?product_id=${encodeURIComponent(productId)}`);
    if (!res.ok) throw new Error('Failed to load product detail');
    const data = await res.json();
    const item = data.item || {};

    // Get all product images from the images array returned by backend
    const toImgUrl = (val) => {
      if (!val) return '';
      const s = String(val);
      if (/^https?:\/\//i.test(s)) return s;
      if (s.startsWith('/static/')) return s;
      if (s.startsWith('/uploads/')) return `/static${s}`;
      if (s.startsWith('uploads/')) return `/static/${s}`;
      if (s.startsWith('/')) return s;
      return `/static/uploads/${s}`;
    };
    
    // Use the images array from backend (all product images)
    const images = (item.images || [])
      .filter(Boolean)
      .map(toImgUrl)
      .filter(u => !!u);

    // Compute display status and render grid with key fields
    const displayStatus = item.status === 'live' ? 'approved' : (item.status || '—');
    const fields = [
      ['Product ID', item.product_id ?? productId],
      ['Product Name', item.product_name || fallbackName],
      ['Seller', item.store_name || item.owner_name || fallbackSeller || '—'],
      ['Category', item.category || '—'],
      ['Price', item.price != null ? item.price : '—'],
      ['Created At', item.created_at || '—'],
      ['Status', displayStatus]
    ];

    const grid = fields.map(([label, val]) => `
      <div class="info-group"><div class="info-label">${label}</div><div class="info-value">${val}</div></div>
    `).join('');

    const imgs = images.length ? `
      <div style="display:flex; gap:10px; flex-wrap:wrap; justify-content:center; margin:6px 0 10px 0;">
        ${images.map((u, idx) => `
          <img src="${u}" alt="Product Image" onclick="openImageViewer('${u}')" style="max-width:120px; max-height:120px; border-radius:6px; border:1px solid rgba(255,255,255,0.1); object-fit:cover; cursor: pointer; transition: transform 0.2s ease;" onmouseover="this.style.transform='scale(1.05)'" onmouseout="this.style.transform='scale(1)'" />
        `).join('')}
      </div>
    ` : '';

    modalBody.innerHTML = `
      <div style="text-align: center; margin-bottom: 10px;">
        <h3 style="margin: 6px 0 2px 0; color: #fff; font-size: 16px; font-weight: 600;">${item.product_name || fallbackName}</h3>
        <p style="margin: 0; color: rgba(255,255,255,0.6); font-size: 11px;">${item.store_name || item.owner_name || fallbackSeller || ''}</p>
      </div>
      ${imgs}
      <div class="product-info-grid" style="gap: 8px;">${grid}</div>
      <div style="display: flex; gap: 10px; justify-content: center; margin-top: 12px; padding-top: 12px; border-top: 1px solid rgba(255,255,255,0.1);">
        ${displayStatus !== 'approved' ? `<button class="btn-approve" onclick="approveProduct('${productId}')" style="flex: 1; max-width: 140px;">APPROVE</button>` : ''}
        ${displayStatus !== 'rejected' ? `<button class="btn-reject" onclick="rejectProduct('${productId}')" style="flex: 1; max-width: 140px;">REJECT</button>` : ''}
      </div>
    `;
  } catch (e) {
    console.error(e);
    // Fallback to row-based view
    const isPending = row ? /pending/i.test(row.children[5].innerText) : false;
    const statusText = row ? row.children[5].innerText.toLowerCase() : '';
    const isApproved = /approved/i.test(statusText);
    const isRejected = /rejected/i.test(statusText);
    modalBody.innerHTML = `
      <div style="text-align: center; margin-bottom: 20px;">
        <h3 style="margin: 10px 0 5px 0; color: #fff;">${fallbackName}</h3>
        <p style="margin: 0; color: #fff; font-size: 14px;">${fallbackSeller}</p>
      </div>
      <div class="product-info-grid">
        <div class="info-group"><div class="info-label">Price</div><div class="info-value">${row ? row.children[3].innerText : '—'}</div></div>
        <div class="info-group"><div class="info-label">Submitted</div><div class="info-value">${row ? row.children[4].innerText : '—'}</div></div>
        <div class="info-group"><div class="info-label">Status</div><div class="info-value">${row ? row.children[5].innerText : '—'}</div></div>
      </div>
      <div style="display: flex; flex-direction: column; gap: 12px; justify-content: center; margin-top: 25px; padding-top: 20px; border-top: 1px solidrgb(255, 255, 255); max-width: 200px; margin-left: auto; margin-right: auto;">
        ${!isApproved ? `<button class="btn-approve" onclick="approveProduct('${productId}')">APPROVE</button>` : ''}
        ${!isRejected ? `<button class="btn-reject" onclick="rejectProduct('${productId}')">REJECT</button>` : ''}
      </div>
    `;
  }
}

// Report product (placeholder)
function reportProduct(productId) {
  const reportModal = document.getElementById('reportModal');
  reportModal.dataset.productId = productId;
  reportModal.style.display = 'block';
}

// Toggle three dots menu
function toggleThreeDots(productId) {
  const menu = document.getElementById(`three-dots-${productId}`);
  const allMenus = document.querySelectorAll('.three-dots-content');
  allMenus.forEach(m => { if (m !== menu) m.classList.remove('show'); });
  menu.classList.toggle('show');
}

function closeThreeDots(productId) {
  const menu = document.getElementById(`three-dots-${productId}`);
  if (menu) menu.classList.remove('show');
}

// Modal helpers
function closeDetailModal() { document.getElementById('detailModal').style.display = 'none'; }
function closeReportModal() { const rm = document.getElementById('reportModal'); rm.style.display = 'none'; const f = document.getElementById('reportForm'); f && f.reset(); }

function handleReportSubmission() {
  const productId = document.getElementById('reportModal').dataset.productId;
  console.log('Report submitted for product:', productId);
  alert('Report submitted successfully!');
  closeReportModal();
}

// --- Image Viewer ---
function openImageViewer(imageUrl) {
  const viewer = document.getElementById('imageViewer');
  const viewerImg = document.getElementById('viewerImage');
  if (viewer && viewerImg) {
    viewerImg.src = imageUrl;
    viewer.style.display = 'flex';
  }
}

function closeImageViewer() {
  const viewer = document.getElementById('imageViewer');
  if (viewer) {
    viewer.style.display = 'none';
  }
}

// --- Loading Helpers ---
function setProductActionLoading(id, action, isLoading) {
  const menuApproveBtn = document.querySelector(`#three-dots-${id} .btn-approve`);
  const menuRejectBtn = document.querySelector(`#three-dots-${id} .btn-reject`);
  const modalApproveBtn = document.querySelector('#detailModal .btn-approve');
  const modalRejectBtn = document.querySelector('#detailModal .btn-reject');

  if (action === 'approve') {
    if (menuApproveBtn) {
      menuApproveBtn.disabled = isLoading;
      menuApproveBtn.innerHTML = isLoading ? '<span class="spinner"></span> Approving…' : 'Approve';
    }
    if (modalApproveBtn) {
      modalApproveBtn.disabled = isLoading;
      modalApproveBtn.innerHTML = isLoading ? '<span class="spinner"></span> APPROVING…' : 'APPROVE';
    }
  } else if (action === 'reject') {
    if (menuRejectBtn) {
      menuRejectBtn.disabled = isLoading;
      menuRejectBtn.innerHTML = isLoading ? '<span class="spinner"></span> Rejecting…' : 'Reject';
    }
    if (modalRejectBtn) {
      modalRejectBtn.disabled = isLoading;
      modalRejectBtn.innerHTML = isLoading ? '<span class="spinner"></span> REJECTING…' : 'REJECT';
    }
  }
}

// Search functionality
document.addEventListener('DOMContentLoaded', function() {
  const searchInput = document.querySelector('.search input');
  if (searchInput) {
    searchInput.addEventListener('input', function(e) {
      const searchTerm = e.target.value.toLowerCase();
      const rows = document.querySelectorAll('.seller-row');
      rows.forEach(row => {
        const text = row.textContent.toLowerCase();
        row.style.display = text.includes(searchTerm) ? 'grid' : 'none';
      });
    });
  }
});
