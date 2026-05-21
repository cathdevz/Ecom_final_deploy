// Super Admin Customer Management Page - Connected to backend (customers=buyers)
let currentStatus = 'all';
const basePath = (window.location.pathname.startsWith('/super-admin')) ? '/super-admin' : '';

document.addEventListener('DOMContentLoaded', function() {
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

function setupEventListeners() {
  // Tab switching
  const tabs = document.querySelectorAll('.tab');
  tabs.forEach(tab => {
    tab.addEventListener('click', function() {
      const status = this.dataset.status; // all | active | banned
      tabs.forEach(t => t.classList.remove('is-active'));
      this.classList.add('is-active');
      currentStatus = status;
      loadData(status);
    });
  });
}

async function loadData(status) {
  const tableBody = document.getElementById('customer-table-body');
  const emptyStateEl = document.getElementById('emptyState');
  if (!tableBody) return;

  try {
    // Show loading state
    tableBody.innerHTML = '<div class="loading-state"><div class="loading-spinner"></div>Loading customers...</div>';
    if (emptyStateEl) emptyStateEl.style.display = 'none';

    const res = await fetch(`${basePath}/api/customers/list?status=${encodeURIComponent(status)}`);
    if (!res.ok) throw new Error('Failed to load customers');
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
      const row = createTableRow(mapCustomer(item));
      tableBody.appendChild(row);
    });
  } catch (e) {
    console.error(e);
    // On error, show error state
    if (emptyStateEl) emptyStateEl.style.display = 'none';
    tableBody.innerHTML = '<div class="loading-state" style="color: #ff4444;">Error loading customers</div>';
  }
}

function mapCustomer(item) {
  return {
    id: item.id,
    name: item.name || 'Customer',
    email: item.email || '—',
    phone: item.phone || '—',
    registrationDate: item.created_at || '—',
    totalOrders: item.total_orders || 0,
    status: item.status || 'approved'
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
    <div>${item.registrationDate}</div>
    <div>${item.totalOrders}</div>
    <div><span class="status-badge ${statusClass}">${statusText}</span></div>
    <div>
      <div class="vertical-buttons">
        <button class="btn-view" onclick="viewCustomer('${item.id}')">VIEW</button>
      </div>
    </div>
  `;

  return row;
}

async function banCustomer(id) {
  try {
    const res = await fetch(`${basePath}/api/customers/ban`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ user_id: id })
    });
    if (!res.ok) throw new Error('Ban failed');
    loadData(currentStatus);
  } catch (e) { console.error(e); alert('Failed to ban customer'); }
  toggleThreeDots(id);
}

async function unbanCustomer(id) {
  try {
    const res = await fetch(`${basePath}/api/customers/unban`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ user_id: id })
    });
    if (!res.ok) throw new Error('Unban failed');
    loadData(currentStatus);
  } catch (e) { console.error(e); alert('Failed to unban customer'); }
  toggleThreeDots(id);
}

function toggleThreeDots(id) {
  document.querySelectorAll('.three-dots-content').forEach(menu => { if (menu.id !== `three-dots-${id}`) menu.classList.remove('show'); });
  const menu = document.getElementById(`three-dots-${id}`);
  menu.classList.toggle('show');
}

// View customer details (simple from the row)
async function viewCustomer(customerId) {
  const row = document.querySelector(`.seller-row[data-id='${customerId}']`);
  const modalBody = document.getElementById('modal-body');
  if (!modalBody) return;

  // Optimistic header using row name while fetching full details
  const fallbackName = row ? row.children[0].innerText : 'Customer';
  modalBody.innerHTML = `
    <div style="text-align: center; margin-bottom: 20px;">
      <h3 style="margin: 10px 0 5px 0; color: #333;">${fallbackName}</h3>
      <p style="margin: 0; color: #666; font-size: 14px;">Customer</p>
    </div>
    <div class="customer-info-grid">
      <div class="info-group"><div class="info-label">Loading...</div><div class="info-value"></div></div>
    </div>
  `;
  const detailModal = document.getElementById('detailModal');
  detailModal.style.display = 'block';

  try {
    const res = await fetch(`${basePath}/api/users/detail?user_id=${encodeURIComponent(customerId)}`);
    if (!res.ok) throw new Error('Failed to load user detail');
    const data = await res.json();
    const item = data.item || {};

    // Allowlist for Buyer registration fields
    const fieldsOrder = [
      'id', 'full_name', 'first_name', 'mi', 'middle_name', 'last_name', 'email', 'phone'
    ];
    const SENSITIVE = new Set(['password','pass','pwd','password_hash','hashed_password','salt','reset_token','verification_code','otp','token','api_key','secret']);
    const ALLOW = new Set(fieldsOrder.map(f => String(f).toLowerCase()));
    const entries = [];
    fieldsOrder.forEach(k => { if (k in item && !SENSITIVE.has(String(k).toLowerCase())) entries.push([k, item[k]]); });
    // Do not add any extra fields beyond allowlist for buyer

    const label = (k) => k.replace(/_/g,' ').replace(/\b\w/g, c => c.toUpperCase());
    const toFileUrl = (val) => {
      if (!val) return '';
      const s = String(val);
      if (/^https?:\/\//i.test(s)) return s;
      if (s.startsWith('/static/')) return s;
      if (s.startsWith('/uploads/')) return `/static${s}`;
      if (s.startsWith('uploads/')) return `/static/${s}`;
      if (s.startsWith('/')) return s;
      return `/static/uploads/${s}`;
    };
    const grid = entries.map(([k,v]) => {
      const safeVal = (v === null || v === undefined || v === '') ? '—' : String(v);
      return `
        <div class="info-group">
          <div class="info-label">${label(k)}</div>
          <div class="info-value">${safeVal}</div>
        </div>`;
    }).join('');

    const userName = item.full_name || (item.first_name && item.last_name ? `${item.first_name || ''} ${item.last_name || ''}`.trim() : fallbackName);
    const firstLetter = userName.charAt(0).toUpperCase();
    const avatarUrl = item.profile_image || item.avatar || item.photo || '';
    const avatarHtml = avatarUrl 
      ? `<img src="${toFileUrl(avatarUrl)}" alt="${userName}" style="width: 80px; height: 80px; border-radius: 50%; object-fit: cover; border: 3px solid rgba(255,255,255,0.2);" onerror="this.style.display='none'; this.nextElementSibling.style.display='flex';" /><div style="display: none; width: 80px; height: 80px; border-radius: 50%; background: linear-gradient(135deg, #4a5568, #2d3748); color: white; font-size: 32px; font-weight: 700; align-items: center; justify-content: center; border: 3px solid rgba(255,255,255,0.2);">${firstLetter}</div>`
      : `<div style="width: 80px; height: 80px; border-radius: 50%; background: linear-gradient(135deg, #4a5568, #2d3748); color: white; font-size: 32px; font-weight: 700; display: flex; align-items: center; justify-content: center; border: 3px solid rgba(255,255,255,0.2); margin: 0 auto;">${firstLetter}</div>`;
    
    modalBody.innerHTML = `
      <div style="text-align: center; margin-bottom: 12px;">
        ${avatarHtml}
        <h3 style="margin: 10px 0 2px 0; color: #ffffff; font-size: 16px; font-weight: 600;">${userName}</h3>
        <p style="margin: 0; color: rgba(255,255,255,0.6); font-size: 11px;">ID: ${item.id ?? customerId}</p>
      </div>
      <div class="customer-info-grid" style="gap: 8px;">
        ${grid}
      </div>
    `;
  } catch (e) {
    console.error(e);
    // Fallback to row-only details plus ID
    if (row) {
      modalBody.innerHTML = `
        <div style="text-align: center; margin-bottom: 20px;">
          <h3 style="margin: 10px 0 5px 0; color: #fff;">${row.children[0].innerText}</h3>
          <p style="margin: 0; color: #fff; font-size: 14px;">User ID: ${customerId}</p>
        </div>
        <div class="customer-info-grid">
          <div class="info-group"><div class="info-label">Email</div><div class="info-value">${row.children[1].innerText}</div></div>
          <div class="info-group"><div class="info-label">Phone</div><div class="info-value">${row.children[2].innerText}</div></div>
          <div class="info-group"><div class="info-label">Registration Date</div><div class="info-value">${row.children[3].innerText}</div></div>
          <div class="info-group"><div class="info-label">Status</div><div class="info-value">${row.children[5].innerText}</div></div>
        </div>
      `;
    } else {
      modalBody.innerHTML = `<div class="customer-info-grid"><div class="info-group"><div class="info-label">Error</div><div class="info-value">Failed to load user details.</div></div></div>`;
    }
  }
}

// Report customer (placeholder)
function reportCustomer(customerId) {
  const reportModal = document.getElementById('reportModal');
  reportModal.dataset.customerId = customerId;
  reportModal.style.display = 'block';
}

// Close detail modal / report modal
function closeDetailModal() { document.getElementById('detailModal').style.display = 'none'; }
function closeReportModal() { const rm = document.getElementById('reportModal'); rm.style.display = 'none'; const f = document.getElementById('reportForm'); f && f.reset(); }

// Handle report submission (placeholder)
function handleReportSubmission() {
  const customerId = document.getElementById('reportModal').dataset.customerId;
  console.log('Report submitted for customer:', customerId);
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
