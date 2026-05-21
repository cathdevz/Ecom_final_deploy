// Super Admin Rider Approvals - Connected to backend
let currentStatus = 'all';

// API base: from server-injected __RIDER_API_BASE__ or fallback from pathname
const basePath = (typeof window.__RIDER_API_BASE__ === 'string' ? window.__RIDER_API_BASE__ : null)
  ?? ((window.location.pathname.includes('super-admin')) ? '/super-admin' : '');

document.addEventListener('DOMContentLoaded', function() {
  console.log('=== RIDER APPROVALS PAGE LOADED ===');
  console.log('Modal body element:', document.getElementById('modal-body'));
  console.log('Detail modal element:', document.getElementById('detailModal'));
  setupEventListeners();
  loadData('all');
  
  // Close 3-dots menus when clicking outside
  document.addEventListener('click', function(event) {
    if (!event.target.closest('.three-dots-menu')) {
      document.querySelectorAll('.three-dots-content').forEach(menu => {
        menu.classList.remove('show');
      });
    }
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
    const detailModal = document.getElementById('detailModal');
    const reportModal = document.getElementById('reportModal');
    if (event.target === detailModal) {
      closeDetailModal();
    }
    if (event.target === reportModal) {
      closeReportModal();
    }
  });

  // Report form submission
  const reportForm = document.getElementById('reportForm');
  if (reportForm) {
    reportForm.addEventListener('submit', function(e) {
      e.preventDefault();
      handleReportSubmission();
    });
  }
});

function closeThreeDots(id) {
  const menu = document.getElementById(`three-dots-${id}`);
  if (menu) menu.classList.remove('show');
}

// --- Loading Helpers ---
function setRiderActionLoading(id, action, isLoading) {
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
      loadData(status);
    });
  });
}

async function loadData(status) {
  const tableBody = document.getElementById('rider-table-body');
  const emptyStateEl = document.getElementById('emptyState');
  if (!tableBody) return;

  try {
    // Show loading state
    tableBody.innerHTML = '<div class="loading-state"><div class="loading-spinner"></div>Loading riders...</div>';
    if (emptyStateEl) emptyStateEl.style.display = 'none';

    const res = await fetch(`${basePath}/api/users/list?role=rider&status=${encodeURIComponent(status)}`, { credentials: 'same-origin' });
    if (res.status === 401) {
      window.location = `${basePath}/login`;
      return;
    }
    if (!res.ok) throw new Error('Failed to fetch riders');
    const data = await res.json();
    const items = Array.isArray(data.items) ? data.items : [];

    // Toggle built-in empty state visibility
    if (emptyStateEl) emptyStateEl.style.display = items.length === 0 ? 'flex' : 'none';

    if (items.length === 0) {
      tableBody.innerHTML = '';
      return;
    }

    tableBody.innerHTML = '';
    items.forEach(item => {
      const row = createTableRow(mapRider(item));
      tableBody.appendChild(row);
    });
  } catch (e) {
    console.error(e);
    // On error, show error state
    if (emptyStateEl) emptyStateEl.style.display = 'none';
    tableBody.innerHTML = '<div class="loading-state" style="color: #ff4444;">Error loading riders</div>';
  }
}

function mapRider(r) {
  return {
    id: r.id,
    name: r.full_name || 'Rider',
    email: r.email || '—',
    phone: r.phone || '—',
    vehicleType: r.vehicle_type || '—',
    licenseNumber: r.plate_number || '—',
    address: r.address || '—',
    status: r.status || 'pending',
    registrationDate: r.created_at
  };
}

function createTableRow(item) {
  const row = document.createElement('div');
  row.className = 'seller-row';
  row.dataset.id = item.id;

  const statusClass = `status-${item.status}`;
  const statusText = item.status.charAt(0).toUpperCase() + item.status.slice(1);

  row.innerHTML = `
    <div>${item.name}</div>
    <div>${item.email}</div>
    <div>${item.phone}</div>
    <div>${item.vehicleType}</div>
    <div>${item.licenseNumber}</div>
    <div><span class="status-badge ${statusClass}">${statusText}</span></div>
    <div>
      <div class="vertical-buttons">
        <button class="btn-view" onclick="viewRider('${item.id}')">VIEW</button>
      </div>
    </div>
  `;

  return row;
}

async function approveRider(id) {
  const __start = Date.now();
  try {
    setRiderActionLoading(id, 'approve', true);
    const body = JSON.stringify({ user_id: id });
    const opts = { method: 'POST', headers: { 'Content-Type': 'application/json' }, body, credentials: 'same-origin' };
    let res = await fetch(`${basePath}/api/users/approve`, opts);
    if (res.status === 404) {
      const alt = basePath ? '/api/users/approve' : '/super-admin/api/users/approve';
      res = await fetch(alt, opts);
    }
    if (!res.ok) throw new Error(`Approve failed: ${res.status}`);
    await loadData(currentStatus);
    // Close detail modal if open
    const dm = document.getElementById('detailModal');
    if (dm && dm.style.display === 'block') {
      closeDetailModal();
    }
  } catch (e) {
    console.error('Approve error:', e);
    alert(`Failed to approve rider: ${e.message}`);
  } finally {
    const __elapsed = Date.now() - __start;
    if (__elapsed < 2000) await delay(2000 - __elapsed);
    setRiderActionLoading(id, 'approve', false);
  }
  closeThreeDots(id);
}

async function rejectRider(id) {
  const __start = Date.now();
  try {
    setRiderActionLoading(id, 'reject', true);
    const body = JSON.stringify({ user_id: id });
    const opts = { method: 'POST', headers: { 'Content-Type': 'application/json' }, body, credentials: 'same-origin' };
    let res = await fetch(`${basePath}/api/users/reject`, opts);
    if (res.status === 404) {
      const alt = basePath ? '/api/users/reject' : '/super-admin/api/users/reject';
      res = await fetch(alt, opts);
    }
    if (!res.ok) throw new Error(`Reject failed: ${res.status}`);
    await loadData(currentStatus);
    // Close detail modal if open
    const dm = document.getElementById('detailModal');
    if (dm && dm.style.display === 'block') {
      closeDetailModal();
    }
  } catch (e) {
    console.error('Reject error:', e);
    alert(`Failed to reject rider: ${e.message}`);
  } finally {
    const __elapsed = Date.now() - __start;
    if (__elapsed < 2000) await delay(2000 - __elapsed);
    setRiderActionLoading(id, 'reject', false);
  }
  closeThreeDots(id);
}

function toggleThreeDots(id) {
  // Close all other 3-dots menus
  document.querySelectorAll('.three-dots-content').forEach(menu => {
    if (menu.id !== `three-dots-${id}`) {
      menu.classList.remove('show');
    }
  });
  
  // Toggle current 3-dots menu
  const menu = document.getElementById(`three-dots-${id}`);
  menu.classList.toggle('show');
}

// View rider details
async function viewRider(riderId) {
  console.log('Opening rider modal for ID:', riderId);
  const row = document.querySelector(`.seller-row[data-id='${riderId}']`);
  console.log('Found row:', row);
  const modalBody = document.getElementById('modal-body');
  console.log('Found modal body:', modalBody);
  if (!modalBody) return;

  const fallbackName = row ? row.children[0].innerText : 'Rider';
  modalBody.innerHTML = `
    <div style=\"text-align: center; margin-bottom: 20px;\">\n      <h3 style=\"margin: 10px 0 5px 0; color: #333;\">${fallbackName}</h3>\n      <p style=\"margin: 0; color: #666; font-size: 14px;\">User ID: ${riderId}</p>\n    </div>\n    <div class=\"rider-info-grid\">\n      <div class=\"info-group\"><div class=\"info-label\">Loading...</div><div class=\"info-value\"></div></div>\n    </div>\n  `;
  const detailModal = document.getElementById('detailModal');
  detailModal.style.display = 'block';
  console.log('Modal displayed with loading state');
  console.log('Modal body HTML length:', modalBody.innerHTML.length);

  try {
    const detailUrl = `${basePath}/api/users/detail?user_id=${encodeURIComponent(riderId)}`;
    let res = await fetch(detailUrl, { credentials: 'same-origin' });
    // Retry with alternate basePath if 404 (different app mounting)
    if (!res.ok && basePath === '' && !window.location.pathname.includes('super-admin')) {
      res = await fetch(`/super-admin/api/users/detail?user_id=${encodeURIComponent(riderId)}`, { credentials: 'same-origin' });
    } else if (!res.ok && basePath === '/super-admin') {
      res = await fetch(`/api/users/detail?user_id=${encodeURIComponent(riderId)}`, { credentials: 'same-origin' });
    }
    if (!res.ok) {
      const errText = await res.text();
      console.error('Rider detail fetch failed:', res.status, errText);
      throw new Error('Failed to load rider details');
    }
    const data = await res.json();
    console.log('[RIDER API] Response data:', data);
    console.log('[RIDER API] Item from data:', data.item);
    const item = data.item || {};
    console.log('[RIDER API] Available fields in item:', Object.keys(item));
    console.log('[RIDER API] Full item data:', item);
    
    // Debug: Check for specific fields
    console.log('[RIDER API] Checking key fields:');
    console.log('  - address:', item.address);
    console.log('  - drivers_license_image:', item.drivers_license_image);
    console.log('  - orcr_image:', item.orcr_image);
    console.log('  - plate_number:', item.plate_number);

    // Get value from item, supporting different key casings from API/DB
    const getVal = (obj, key) => {
      if (obj == null) return null;
      if (key in obj) return obj[key];
      const lower = key.toLowerCase();
      const found = Object.keys(obj).find(k => String(k).toLowerCase() === lower);
      return found !== undefined ? obj[found] : null;
    };

    // All rider-relevant fields — always show every field (use — when empty)
    const fieldsOrder = [
      'id','full_name','email','phone','plate_number','vehicle_type','address',
      'region','province','city','barangay','street','postal_code',
      'drivers_license_image','orcr_image','status','created_at'
    ];
    const SENSITIVE = new Set(['password','pass','pwd','password_hash','hashed_password','salt','reset_token','verification_code','otp','token','api_key','secret']);
    const entries = [];
    fieldsOrder.forEach(k => {
      if (SENSITIVE.has(String(k).toLowerCase())) return;
      entries.push([k, getVal(item, k)]);
    });

    const label = (k) => {
      const labels = {
        'id': 'User ID',
        'full_name': 'Full Name',
        'email': 'Email',
        'phone': 'Phone Number',
        'plate_number': 'Plate Number',
        'vehicle_type': 'Vehicle Type',
        'address': 'Address',
        'region': 'Region',
        'province': 'Province',
        'city': 'City',
        'barangay': 'Barangay',
        'street': 'Street',
        'postal_code': 'Postal Code',
        'drivers_license_image': 'Driver\'s License',
        'orcr_image': 'OR/CR Document',
        'status': 'Status',
        'created_at': 'Registration Date'
      };
      return labels[k] || k.replace(/_/g,' ').replace(/\b\w/g, c => c.toUpperCase());
    };
    const FILE_FIELDS = new Set(['drivers_license_image','orcr_image']);
    const DATE_FIELDS = new Set(['created_at']);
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
    const formatDate = (val) => {
      if (val == null || val === '') return '—';
      try {
        const d = new Date(val);
        if (isNaN(d.getTime())) return String(val);
        return d.toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
      } catch { return String(val); }
    };
    const gridEntries = entries.filter(([k]) => !['address','street','postal_code','drivers_license_image','orcr_image'].includes(String(k).toLowerCase()));
    const grid = gridEntries.map(([k,v]) => {
      const isFile = FILE_FIELDS.has(String(k).toLowerCase());
      const isDate = DATE_FIELDS.has(String(k).toLowerCase());
      const safeVal = (v === null || v === undefined || v === '') ? '—' : (isDate ? formatDate(v) : String(v));
      const valHtml = isFile && safeVal !== '—'
        ? `<a href="${toFileUrl(safeVal)}" target="_blank" rel="noopener">Open file</a>`
        : safeVal;
      return `\n        <div class="info-group">\n          <div class="info-label">${label(k)}</div>\n          <div class="info-value">${valHtml}</div>\n        </div>`;
    }).join('');

    // Address section - prominent for admin review
    const addressVal = getVal(item, 'address') || '';
    const streetVal = getVal(item, 'street') || '';
    const postalVal = getVal(item, 'postal_code') || '';
    const fullAddress = [addressVal, streetVal, postalVal].filter(Boolean).join(', ') || '—';
    console.log('[RIDER] Address resolved to:', fullAddress);

    // Uploaded IDs section - 2 links for admin to check - check multiple field name variations
    const dlVal = getVal(item, 'drivers_license_image') || getVal(item, 'driver_license_image') || getVal(item, 'license_image') || getVal(item, 'drivers_license') || '';
    const orcrVal = getVal(item, 'orcr_image') || getVal(item, 'or_cr_image') || getVal(item, 'orcrimage') || getVal(item, 'orcr') || '';
    
    console.log('[RIDER] Driver\'s License resolved to:', dlVal);
    console.log('[RIDER] OR/CR resolved to:', orcrVal);
    
    const dlUrl = (dlVal && String(dlVal).trim()) ? toFileUrl(String(dlVal)) : '';
    const orcrUrl = (orcrVal && String(orcrVal).trim()) ? toFileUrl(String(orcrVal)) : '';
    const dlLink = dlUrl
      ? `<a href="${dlUrl}" target="_blank" rel="noopener" style="display: inline-flex; align-items: center; gap: 6px; padding: 8px 14px; background: linear-gradient(135deg, #3b82f6, #2563eb); color: white; border-radius: 8px; text-decoration: none; font-size: 13px; font-weight: 500;">View Driver's License</a>`
      : `<span style="padding: 8px 14px; background: rgba(255,255,255,0.08); border-radius: 8px; font-size: 13px; color: rgba(255,255,255,0.5);">Not uploaded</span>`;
    const orcrLink = orcrUrl
      ? `<a href="${orcrUrl}" target="_blank" rel="noopener" style="display: inline-flex; align-items: center; gap: 6px; padding: 8px 14px; background: linear-gradient(135deg, #10b981, #059669); color: white; border-radius: 8px; text-decoration: none; font-size: 13px; font-weight: 500;">View OR/CR</a>`
      : `<span style="padding: 8px 14px; background: rgba(255,255,255,0.08); border-radius: 8px; font-size: 13px; color: rgba(255,255,255,0.5);">Not uploaded</span>`;
    const addressBlock = `
      <div style="background: rgba(255,255,255,0.05); border-radius: 12px; padding: 14px; margin-bottom: 12px; border: 1px solid rgba(255,255,255,0.08);">
        <div style="font-weight: 600; color: #93c5fd; margin-bottom: 8px; font-size: 12px; text-transform: uppercase;">Address</div>
        <div style="color: #e6eef8; line-height: 1.5;">${fullAddress}</div>
      </div>
    `;

    const userName = (getVal(item, 'full_name') || fallbackName).trim() || 'Rider';
    const firstLetter = userName.charAt(0).toUpperCase();
    const avatarUrl = getVal(item, 'profile_image') || getVal(item, 'avatar') || getVal(item, 'photo') || getVal(item, 'avatar_url') || '';
    const avatarHtml = avatarUrl 
      ? `<img src="${toFileUrl(String(avatarUrl))}" alt="${userName}" style="width: 80px; height: 80px; border-radius: 50%; object-fit: cover; border: 3px solid rgba(255,255,255,0.2);" onerror="this.style.display='none'; this.nextElementSibling.style.display='flex';" /><div style="display: none; width: 80px; height: 80px; border-radius: 50%; background: linear-gradient(135deg, #4a5568, #2d3748); color: white; font-size: 32px; font-weight: 700; align-items: center; justify-content: center; border: 3px solid rgba(255,255,255,0.2);">${firstLetter}</div>`
      : `<div style="width: 80px; height: 80px; border-radius: 50%; background: linear-gradient(135deg, #4a5568, #2d3748); color: white; font-size: 32px; font-weight: 700; display: flex; align-items: center; justify-content: center; border: 3px solid rgba(255,255,255,0.2);">${firstLetter}</div>`;

    const status = String(getVal(item, 'status') || getRowStatus(row) || 'pending').toLowerCase();
    
    const docsBlockRider = `
      <div style="background: rgba(255,255,255,0.05); border-radius: 12px; padding: 14px; margin-bottom: 12px; border: 1px solid rgba(255,255,255,0.08);">
        <div style="font-weight: 600; color: #93c5fd; margin-bottom: 8px; font-size: 12px; text-transform: uppercase;">Uploaded Documents (for admin check)</div>
        <div style="display: flex; flex-wrap: wrap; gap: 10px;">${dlLink}${orcrLink}</div>
      </div>
    `;
    
    modalBody.innerHTML = `
      <div style="text-align: center; margin-bottom: 12px; display: flex; flex-direction: column; align-items: center;">
        ${avatarHtml}
        <h3 style="margin: 10px 0 2px 0; color: #ffffff; font-size: 16px; font-weight: 600;">${userName}</h3>
        <p style="margin: 0; color: rgba(255,255,255,0.6); font-size: 11px;">ID: ${item.id ?? riderId}</p>
      </div>
      ${addressBlock}
      ${docsBlockRider}
      <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px;">
        ${grid}
      </div>
      <div style="display: flex; gap: 10px; justify-content: center; margin-top: 12px; padding-top: 12px; border-top: 1px solid rgba(255,255,255,0.1);">
        ${status === 'pending' ? `<button class="btn-approve" data-inline-approve onclick="approveRider('${riderId}')" style="flex: 1; max-width: 140px;">APPROVE</button>` : ''}
        ${status === 'pending' ? `<button class="btn-reject" data-inline-reject onclick="rejectRider('${riderId}')" style="flex: 1; max-width: 140px;">REJECT</button>` : ''}
      </div>
    `;
  } catch (e) {
    console.error('Rider detail error:', e);
    if (row) {
      const statusFallback = String(getRowStatus(row) || 'pending').toLowerCase();
      modalBody.innerHTML = `
        <div style="text-align: center; margin-bottom: 12px; display: flex; flex-direction: column; align-items: center;">
          <h3 style="margin: 10px 0 2px 0; color: #ffffff; font-size: 16px; font-weight: 600;">${fallbackName}</h3>
          <p style="margin: 0; color: rgba(255,255,255,0.6); font-size: 11px;">User ID: ${riderId}</p>
        </div>
        <div style="background: rgba(255,255,255,0.05); border-radius: 12px; padding: 14px; margin-bottom: 12px; border: 1px solid rgba(255,255,255,0.08);">
          <div style="font-weight: 600; color: #93c5fd; margin-bottom: 8px; font-size: 12px; text-transform: uppercase;">Address</div>
          <div style="color: #e6eef8; line-height: 1.5;">—</div>
        </div>
        <div style="background: rgba(255,255,255,0.05); border-radius: 12px; padding: 14px; margin-bottom: 12px; border: 1px solid rgba(255,255,255,0.08);">
          <div style="font-weight: 600; color: #93c5fd; margin-bottom: 8px; font-size: 12px; text-transform: uppercase;">Uploaded Documents (for admin check)</div>
          <div style="display: flex; flex-wrap: wrap; gap: 10px;">
            <span style="padding: 8px 14px; background: rgba(255,255,255,0.08); border-radius: 8px; font-size: 13px; color: rgba(255,255,255,0.5);">Not uploaded</span>
            <span style="padding: 8px 14px; background: rgba(255,255,255,0.08); border-radius: 8px; font-size: 13px; color: rgba(255,255,255,0.5);">Not uploaded</span>
          </div>
        </div>
        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px;">
          <div class="info-group"><div class="info-label">Full Name</div><div class="info-value">${row.children[0]?.innerText || '—'}</div></div>
          <div class="info-group"><div class="info-label">Email</div><div class="info-value">${row.children[1]?.innerText || '—'}</div></div>
          <div class="info-group"><div class="info-label">Phone</div><div class="info-value">${row.children[2]?.innerText || '—'}</div></div>
          <div class="info-group"><div class="info-label">Vehicle Type</div><div class="info-value">${row.children[3]?.innerText || '—'}</div></div>
          <div class="info-group"><div class="info-label">Plate Number</div><div class="info-value">${row.children[4]?.innerText || '—'}</div></div>
          <div class="info-group"><div class="info-label">Status</div><div class="info-value">${row.querySelector('.status-badge')?.innerText || statusFallback || '—'}</div></div>
        </div>
        <div style="display: flex; gap: 10px; justify-content: center; margin-top: 12px; padding-top: 12px; border-top: 1px solid rgba(255,255,255,0.1);">
          ${statusFallback === 'pending' ? `<button class="btn-approve" data-inline-approve onclick="approveRider('${riderId}')" style="flex: 1; max-width: 140px;">APPROVE</button>` : ''}
          ${statusFallback === 'pending' ? `<button class="btn-reject" data-inline-reject onclick="rejectRider('${riderId}')" style="flex: 1; max-width: 140px;">REJECT</button>` : ''}
        </div>
      `;
    }
  }
}

// Determine status from row badge
function getRowStatus(rowEl) {
  try {
    const badge = rowEl?.querySelector('.status-badge');
    if (!badge) return null;
    const cls = Array.from(badge.classList).find(c => c.startsWith('status-'));
    return cls ? cls.replace('status-','').toLowerCase() : (badge.textContent || '').trim().toLowerCase();
  } catch { return null; }
}

// Toggle inline buttons - hide only when status is explicitly approved or rejected
function toggleModalActionButtons(status) {
  const s = String(status || 'pending').toLowerCase();
  const hide = ['approved', 'rejected'].includes(s);
  const inlineApprove = document.querySelector('#detailModal [data-inline-approve]');
  const inlineReject  = document.querySelector('#detailModal [data-inline-reject]');
  if (inlineApprove) inlineApprove.style.display = hide ? 'none' : '';
  if (inlineReject)  inlineReject.style.display  = hide ? 'none' : '';
}

// Report rider
function reportRider(riderId) {
  const reportModal = document.getElementById('reportModal');
  reportModal.dataset.riderId = riderId;
  reportModal.style.display = 'block';
}

// Approve/Reject from modal wrappers
async function approveRiderFromModal(riderId) { 
  await approveRider(riderId); 
  closeDetailModal(); 
}
async function rejectRiderFromModal(riderId) { 
  await rejectRider(riderId); 
  closeDetailModal(); 
}

// Close detail modal
function closeDetailModal() {
  const detailModal = document.getElementById('detailModal');
  detailModal.style.display = 'none';
}

// Close report modal
function closeReportModal() {
  const reportModal = document.getElementById('reportModal');
  reportModal.style.display = 'none';
  const reportForm = document.getElementById('reportForm');
  reportForm && reportForm.reset();
}

// Handle report submission
function handleReportSubmission() {
  const riderId = document.getElementById('reportModal').dataset.riderId;
  const violationType = document.getElementById('violationType')?.value || '';
  const severity = document.getElementById('severity')?.value || '';
  const description = document.getElementById('description')?.value || '';

  console.log('Report submitted for rider:', riderId);
  console.log('Violation Type:', violationType);
  console.log('Severity:', severity);
  console.log('Description:', description);

  alert('Report submitted successfully!');
  closeReportModal();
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
