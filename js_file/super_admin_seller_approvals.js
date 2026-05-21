// Super Admin Seller Approvals JavaScript (connected to backend)

// DOM elements
const sellerTableBody = document.getElementById('seller-table-body');
const emptyState = document.getElementById('emptyState');
const detailModal = document.getElementById('detailModal');
const reportModal = document.getElementById('reportModal');
const modalBody = document.getElementById('modal-body');
const reportForm = document.getElementById('reportForm');

// Determine API base depending on whether blueprint is mounted at /super-admin
const basePath = (window.location.pathname.startsWith('/super-admin')) ? '/super-admin' : '';

// Current filter
let currentFilter = 'all'; // all | pending | approved | rejected
let currentData = [];

// Initialize the page
document.addEventListener('DOMContentLoaded', function() {
  loadSellers('all');
  setupEventListeners();
});

// Setup event listeners
function setupEventListeners() {
  // Tab switching
  document.querySelectorAll('.tab').forEach(tab => {
    tab.addEventListener('click', function() {
      document.querySelectorAll('.tab').forEach(t => t.classList.remove('is-active'));
      this.classList.add('is-active');
      currentFilter = this.dataset.status;
      loadSellers(currentFilter);
    });
  });

  // Modal close buttons
  document.querySelectorAll('.close').forEach(closeBtn => {
    closeBtn.addEventListener('click', function() {
      if (this.closest('#detailModal')) {
        closeDetailModal();
      } else if (this.closest('#reportModal')) {
        closeReportModal();
      }
    });
  });

  // Close modal when clicking outside
  window.addEventListener('click', function(event) {
    if (event.target === detailModal) closeDetailModal();
    if (event.target === reportModal) closeReportModal();
  });

  // Report form submission (placeholder)
  if (reportForm) {
    reportForm.addEventListener('submit', function(e) {
      e.preventDefault();
      handleReportSubmission();
    });
  }
}

async function loadSellers(status) {
  try {
    // Show loading state
    sellerTableBody.innerHTML = '<div class="loading-state"><div class="loading-spinner"></div>Loading sellers...</div>';
    emptyState.style.display = 'none';

    const url = `${basePath}/api/users/list?role=seller&status=${encodeURIComponent(status)}`;
    const res = await fetch(url, { credentials: 'same-origin' });
    if (res.status === 401) {
      window.location = `${basePath}/login`;
      return;
    }
    if (!res.ok) throw new Error(`Failed to load sellers: ${res.status}`);
    const data = await res.json();
    currentData = Array.isArray(data.items) ? data.items : [];

    if (currentData.length === 0) {
      sellerTableBody.innerHTML = '';
      emptyState.style.display = 'flex';
      return;
    }

    sellerTableBody.innerHTML = '';
    currentData.forEach(seller => {
      const row = createSellerRow(mapSeller(seller));
      sellerTableBody.appendChild(row);
    });
  } catch (err) {
    console.error(err);
    sellerTableBody.innerHTML = '<div class="loading-state" style="color: #ff4444;">Error loading sellers</div>';
    emptyState.style.display = 'none';
  }
}

function mapSeller(row) {
  return {
    id: row.id,
    name: row.owner_name || row.full_name || row.first_name || 'Seller',
    businessName: row.store_name || '—',
    email: row.email || '—',
    phone: row.phone || '—',
    address: row.address || '—',
    registrationDate: row.created_at,
    status: row.status || 'pending'
  };
}

// Create seller row
function createSellerRow(seller) {
  const row = document.createElement('div');
  row.className = 'seller-row';
  
  const statusClass = `status-${seller.status}`;
  const statusText = seller.status.charAt(0).toUpperCase() + seller.status.slice(1);
  
  row.innerHTML = `
    <div>${seller.name}</div>
    <div>${seller.businessName}</div>
    <div>${seller.email}</div>
    <div>${seller.phone}</div>
    <div>${formatDate(seller.registrationDate)}</div>
    <div><span class="status-badge ${statusClass}">${statusText}</span></div>
    <div>
      <div class="vertical-buttons">
        <button class="btn-view" onclick="viewSeller(${seller.id})">VIEW</button>
      </div>
    </div>
  `;
  
  return row;
}

// View seller details (fetch and show all non-sensitive fields)
async function viewSeller(sellerId) {
  const fallback = currentData.find(s => s.id === sellerId) || {};
  const mapped = mapSeller(fallback);
  modalBody.innerHTML = `
    <div style="text-align: center; margin-bottom: 20px;">
      <h3 style="margin: 10px 0 5px 0; color: #ffffff;">${mapped.name}</h3>
      <p style="margin: 0; color: #ffffff; font-size: 14px;">User ID: ${sellerId}${mapped.businessName ? ` • ${mapped.businessName}` : ''}</p>
    </div>
    <div class="seller-info-grid">
      <div class="info-group"><div class="info-label">Loading...</div><div class="info-value"></div></div>
    </div>
  `;
  detailModal.style.display = 'block';

  try {
    const res = await fetch(`${basePath}/api/users/detail?user_id=${encodeURIComponent(sellerId)}`);
    if (!res.ok) throw new Error('Failed to load seller details');
    const data = await res.json();
    const item = data.item || {};
    
    // Debug: Log what fields are available in the API response
    console.log('[SELLER API] Response received for ID:', sellerId);
    console.log('[SELLER API] Available fields:', Object.keys(item).sort());
    console.log('[SELLER API] Full item:', item);
    
    // Debug: Check for address and document fields
    console.log('[SELLER API] Checking key fields:');
    console.log('  - address:', item.address);
    console.log('  - valid_id:', item.valid_id);
    console.log('  - valid_id_image:', item.valid_id_image);
    console.log('  - business_permit:', item.business_permit);
    console.log('  - business_permit_image:', item.business_permit_image);
    console.log('  - owner_name:', item.owner_name);
    console.log('  - store_name:', item.store_name);

    // Allowlist for Seller registration fields
    const fieldsOrder = [
      'id', 'owner_name', 'store_name', 'email', 'phone', 'address',
      // file-like fields (common variants)
      'valid_id', 'valid_id_image', 'valid_id_photo',
      'business_permit', 'business_permit_image'
    ];
    const SENSITIVE = new Set(['password','pass','pwd','password_hash','hashed_password','salt','reset_token','verification_code','otp','token','api_key','secret']);
    const entries = [];
    fieldsOrder.forEach(k => { if (k in item && !SENSITIVE.has(String(k).toLowerCase())) entries.push([k, item[k]]); });
    // Do not add extra fields beyond allowlist for seller

    const label = (k) => k.replace(/_/g,' ').replace(/\b\w/g, c => c.toUpperCase());

    const FILE_FIELDS = new Set(['valid_id','valid_id_image','valid_id_photo','business_permit','business_permit_image']);
    const toFileUrl = (val) => {
      if (!val) return '';
      const s = String(val);
      if (/^https?:\/\//i.test(s)) return s; // absolute URL
      if (s.startsWith('/static/')) return s; // already under static
      if (s.startsWith('/uploads/')) return `/static${s}`; // move under /static
      if (s.startsWith('uploads/')) return `/static/${s}`; // relative uploads path
      if (s.startsWith('/')) return s; // any other absolute path
      return `/static/uploads/${s}`; // bare filename
    };
    const grid = entries.map(([k,v]) => {
      const isFile = FILE_FIELDS.has(String(k).toLowerCase());
      const safeVal = (v === null || v === undefined || v === '') ? '—' : String(v);
      const valHtml = isFile && safeVal !== '—'
        ? `<a href="${toFileUrl(safeVal)}" target="_blank" rel="noopener">Open file</a>`
        : safeVal;
      return `
        <div class="info-group">
          <div class="info-label">${label(k)}</div>
          <div class="info-value">${valHtml}</div>
        </div>`;
    }).join('');

    const userName = item.owner_name || item.full_name || mapped.name || 'User';
    const firstLetter = userName.charAt(0).toUpperCase();
    const avatarUrl = item.profile_image || item.avatar || item.photo || '';
    const avatarHtml = avatarUrl 
      ? `<img src="${toFileUrl(avatarUrl)}" alt="${userName}" style="width: 80px; height: 80px; border-radius: 50%; object-fit: cover; border: 3px solid rgba(255,255,255,0.2);" onerror="this.style.display='none'; this.nextElementSibling.style.display='flex';" /><div style="display: none; width: 80px; height: 80px; border-radius: 50%; background: linear-gradient(135deg, #4a5568, #2d3748); color: white; font-size: 32px; font-weight: 700; align-items: center; justify-content: center; border: 3px solid rgba(255,255,255,0.2);">${firstLetter}</div>`
      : `<div style="width: 80px; height: 80px; border-radius: 50%; background: linear-gradient(135deg, #4a5568, #2d3748); color: white; font-size: 32px; font-weight: 700; display: flex; align-items: center; justify-content: center; border: 3px solid rgba(255,255,255,0.2); margin: 0 auto;">${firstLetter}</div>`;
    
    // Get address - check multiple possible field names
    const addressVal = item.address || item.full_address || item.street_address || item.location || '—';
    console.log('[SELLER] Address resolved to:', addressVal);
    
    const addressBlock = `
      <div style="background: rgba(255,255,255,0.05); border-radius: 12px; padding: 14px; margin-bottom: 12px; border: 1px solid rgba(255,255,255,0.08);">
        <div style="font-weight: 600; color: #93c5fd; margin-bottom: 8px; font-size: 12px; text-transform: uppercase;">Address</div>
        <div style="color: #e6eef8; line-height: 1.5;">${addressVal}</div>
      </div>
    `;

    // Get documents - check multiple possible field names from Supabase
    const validIdVal = item.valid_id || item.valid_id_image || item.valid_id_photo || item.id_image || item.id_photo || '';
    const businessPermitVal = item.business_permit || item.business_permit_image || item.permit_image || item.business_license || '';
    
    console.log('[SELLER] Valid ID value from API:', validIdVal);
    console.log('[SELLER] Business Permit value from API:', businessPermitVal);
    
    // Helper function to convert file paths to proper URLs
    const fileToUrl = (val) => {
      if (!val) return '';
      const s = String(val).trim();
      if (!s) return '';
      if (/^https?:\/\//i.test(s)) return s; // absolute URL
      if (s.startsWith('/static/')) return s; // already under static
      if (s.startsWith('/uploads/')) return `/static${s}`; // move under /static
      if (s.startsWith('uploads/')) return `/static/${s}`; // relative uploads path
      if (s.startsWith('/')) return s; // any other absolute path
      return `/static/uploads/${s}`; // bare filename
    };
    
    const validIdUrl = (validIdVal && String(validIdVal).trim()) ? fileToUrl(String(validIdVal)) : '';
    const businessPermitUrl = (businessPermitVal && String(businessPermitVal).trim()) ? fileToUrl(String(businessPermitVal)) : '';
    
    console.log('[SELLER] Valid ID resolved URL:', validIdUrl);
    console.log('[SELLER] Business Permit resolved URL:', businessPermitUrl);
    
    const validIdLink = validIdUrl
      ? `<a href="${validIdUrl}" target="_blank" rel="noopener" style="display: inline-flex; align-items: center; gap: 6px; padding: 8px 14px; background: linear-gradient(135deg, #3b82f6, #2563eb); color: white; border-radius: 8px; text-decoration: none; font-size: 13px; font-weight: 500;">View Valid ID</a>`
      : `<span style="padding: 8px 14px; background: rgba(255,255,255,0.08); border-radius: 8px; font-size: 13px; color: rgba(255,255,255,0.5);">Not uploaded</span>`;
    const businessPermitLink = businessPermitUrl
      ? `<a href="${businessPermitUrl}" target="_blank" rel="noopener" style="display: inline-flex; align-items: center; gap: 6px; padding: 8px 14px; background: linear-gradient(135deg, #10b981, #059669); color: white; border-radius: 8px; text-decoration: none; font-size: 13px; font-weight: 500;">View Business Permit</a>`
      : `<span style="padding: 8px 14px; background: rgba(255,255,255,0.08); border-radius: 8px; font-size: 13px; color: rgba(255,255,255,0.5);">Not uploaded</span>`;
    const docsBlock = `
      <div style="background: rgba(255,255,255,0.05); border-radius: 12px; padding: 14px; margin-bottom: 12px; border: 1px solid rgba(255,255,255,0.08);">
        <div style="font-weight: 600; color: #93c5fd; margin-bottom: 8px; font-size: 12px; text-transform: uppercase;">Uploaded Documents (for admin check)</div>
        <div style="display: flex; flex-wrap: wrap; gap: 10px;">${validIdLink}${businessPermitLink}</div>
      </div>
    `;
    
    modalBody.innerHTML = `
      <div style="text-align: center; margin-bottom: 12px; display: flex; flex-direction: column; align-items: center;">
        ${avatarHtml}
        <h3 style="margin: 10px 0 2px 0; color: #ffffff; font-size: 16px; font-weight: 600;">${userName}</h3>
        <p style="margin: 0; color: rgba(255,255,255,0.6); font-size: 11px;">ID: ${item.id ?? sellerId}</p>
      </div>
      ${addressBlock}
      ${docsBlock}
      <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px;">
        ${grid}
      </div>
      <div style="display: flex; gap: 10px; justify-content: center; margin-top: 12px; padding-top: 12px; border-top: 1px solid rgba(255,255,255,0.1);">
        ${mapped.status === 'pending' ? `<button class="btn-approve" onclick="approveSellerFromModal(${sellerId})" style="flex: 1; max-width: 140px;">APPROVE</button>` : ''}
        ${mapped.status === 'pending' ? `<button class="btn-reject" onclick="rejectSellerFromModal(${sellerId})" style="flex: 1; max-width: 140px;">REJECT</button>` : ''}
      </div>
    `;
  } catch (e) {
    console.error('[SELLER] Error:', e);
    // Fallback to basic info with address and documents
    const fallbackAddress = mapped.address || '—';
    console.log('[SELLER FALLBACK] Using address:', fallbackAddress);
    
    modalBody.innerHTML = `
      <div style="text-align: center; margin-bottom: 12px; display: flex; flex-direction: column; align-items: center;">
        <h3 style="margin: 10px 0 2px 0; color: #ffffff; font-size: 16px; font-weight: 600;">${mapped.name}</h3>
        <p style="margin: 0; color: rgba(255,255,255,0.6); font-size: 11px;">User ID: ${sellerId}${mapped.businessName ? ` • ${mapped.businessName}` : ''}</p>
      </div>
      <div style="background: rgba(255,255,255,0.05); border-radius: 12px; padding: 14px; margin-bottom: 12px; border: 1px solid rgba(255,255,255,0.08);">
        <div style="font-weight: 600; color: #93c5fd; margin-bottom: 8px; font-size: 12px; text-transform: uppercase;">Address</div>
        <div style="color: #e6eef8; line-height: 1.5;">${fallbackAddress}</div>
      </div>
      <div style="background: rgba(255,255,255,0.05); border-radius: 12px; padding: 14px; margin-bottom: 12px; border: 1px solid rgba(255,255,255,0.08);">
        <div style="font-weight: 600; color: #93c5fd; margin-bottom: 8px; font-size: 12px; text-transform: uppercase;">Uploaded Documents (for admin check)</div>
        <div style="display: flex; flex-wrap: wrap; gap: 10px;">
          <span style="padding: 8px 14px; background: rgba(255,255,255,0.08); border-radius: 8px; font-size: 13px; color: rgba(255,255,255,0.5);">Not uploaded</span>
          <span style="padding: 8px 14px; background: rgba(255,255,255,0.08); border-radius: 8px; font-size: 13px; color: rgba(255,255,255,0.5);">Not uploaded</span>
        </div>
      </div>
      <div class="seller-info-grid" style="gap: 8px;">
        <div class="info-group"><div class="info-label">Email</div><div class="info-value">${mapped.email}</div></div>
        <div class="info-group"><div class="info-label">Phone</div><div class="info-value">${mapped.phone}</div></div>
        <div class="info-group"><div class="info-label">Business Name</div><div class="info-value">${mapped.businessName}</div></div>
        <div class="info-group"><div class="info-label">Registration Date</div><div class="info-value">${formatDate(mapped.registrationDate)}</div></div>
        <div class="info-group"><div class="info-label">Status</div><div class="info-value"><span class="status-badge status-${mapped.status}">${mapped.status.charAt(0).toUpperCase() + mapped.status.slice(1)}</span></div></div>
      </div>
      <div style="display: flex; gap: 10px; justify-content: center; margin-top: 12px; padding-top: 12px; border-top: 1px solid rgba(255,255,255,0.1);">
        ${mapped.status === 'pending' ? `<button class="btn-approve" onclick="approveSellerFromModal(${sellerId})" style="flex: 1; max-width: 140px;">APPROVE</button>` : ''}
        ${mapped.status === 'pending' ? `<button class="btn-reject" onclick="rejectSellerFromModal(${sellerId})" style="flex: 1; max-width: 140px;">REJECT</button>` : ''}
      </div>
    `;
  }
}

// Report seller (placeholder)
function reportSeller(sellerId) {
  reportModal.dataset.sellerId = sellerId;
  reportModal.style.display = 'block';
}

// Close modals
function closeDetailModal() { detailModal.style.display = 'none'; }
function closeReportModal() { reportModal.style.display = 'none'; reportForm && reportForm.reset(); }

// Handle report submission (placeholder)
function handleReportSubmission() {
  const sellerId = reportModal.dataset.sellerId;
  console.log('Report submitted for seller:', sellerId);
  alert('Report submitted successfully!');
  closeReportModal();
}

// Toggle three dots menu
function toggleThreeDots(sellerId) {
  const menu = document.getElementById(`three-dots-${sellerId}`);
  document.querySelectorAll('.three-dots-content').forEach(m => { if (m !== menu) m.classList.remove('show'); });
  menu.classList.toggle('show');
}

function closeThreeDots(sellerId) {
  const menu = document.getElementById(`three-dots-${sellerId}`);
  if (menu) menu.classList.remove('show');
}

// Approve/Reject helpers
async function approveSeller(id) {
  const __start = Date.now();
  try {
    setSellerActionLoading(id, 'approve', true);
    const res = await fetch(`${basePath}/api/users/approve`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_id: id }),
      credentials: 'same-origin'
    });
    console.log('Approve response status:', res.status);
    console.log('Approve response:', await res.clone().text());
    if (!res.ok) throw new Error(`Approve failed: ${res.status}`);
    await loadSellers(currentFilter);
    // Close detail modal if open
    const dm = document.getElementById('detailModal');
    if (dm && dm.style.display === 'block') {
      closeDetailModal();
    }
  } catch (e) {
    console.error('Approve error:', e);
    alert(`Failed to approve seller: ${e.message}`);
  } finally {
    const __elapsed = Date.now() - __start;
    if (__elapsed < 2000) await delay(2000 - __elapsed);
    setSellerActionLoading(id, 'approve', false);
  }
  closeThreeDots(id);
}

async function rejectSeller(id) {
  const __start = Date.now();
  try {
    setSellerActionLoading(id, 'reject', true);
    const res = await fetch(`${basePath}/api/users/reject`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_id: id }),
      credentials: 'same-origin'
    });
    console.log('Reject response status:', res.status);
    console.log('Reject response:', await res.clone().text());
    if (!res.ok) throw new Error(`Reject failed: ${res.status}`);
    await loadSellers(currentFilter);
    // Close detail modal if open
    const dm = document.getElementById('detailModal');
    if (dm && dm.style.display === 'block') {
      closeDetailModal();
    }
  } catch (e) {
    console.error('Reject error:', e);
    alert(`Failed to reject seller: ${e.message}`);
  } finally {
    const __elapsed = Date.now() - __start;
    if (__elapsed < 2000) await delay(2000 - __elapsed);
    setSellerActionLoading(id, 'reject', false);
  }
  closeThreeDots(id);
}

function approveSellerFromModal(id) { approveSeller(id).then(closeDetailModal); }
function rejectSellerFromModal(id) { rejectSeller(id).then(closeDetailModal); }

// Format date
function formatDate(dateString) {
  if (!dateString) return '—';
  const date = new Date(dateString);
  if (isNaN(date.getTime())) return dateString;
  return date.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' });
}

// --- Loading Helpers ---
function setSellerActionLoading(id, action, isLoading) {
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

function delay(ms) { return new Promise(res => setTimeout(res, ms)); }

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