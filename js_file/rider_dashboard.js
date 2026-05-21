// Rider Dashboard Management
document.addEventListener('DOMContentLoaded', function() {
  initializeDashboard();
  // Initial fetch
  refreshFromServer();
});

function initializeDashboard() {
  // Set up periodic updates from backend every 5 seconds
  setInterval(refreshFromServer, 5000);
}

function updateDashboardStats({ total_deliveries = 0, active_deliveries = 0, total_earnings = 0 } = {}) {
  // Update the stat cards
  const totalDeliveriesEl = document.getElementById('totalDeliveriesNumber');
  const activeDeliveriesEl = document.getElementById('activeDeliveriesNumber');
  const totalEarningsEl = document.getElementById('totalEarningsNumber');
  const todayEarningsEl = document.getElementById('todayEarningsNumber');

  // Hide loading indicators
  document.getElementById('totalDeliveriesLoading').style.display = 'none';
  document.getElementById('activeDeliveriesLoading').style.display = 'none';
  document.getElementById('totalEarningsLoading').style.display = 'none';
  document.getElementById('todayEarningsLoading').style.display = 'none';

  if (totalDeliveriesEl) totalDeliveriesEl.textContent = Number(total_deliveries || 0);
  if (activeDeliveriesEl) activeDeliveriesEl.textContent = Number(active_deliveries || 0);
  if (totalEarningsEl) totalEarningsEl.textContent = `₱${Number(total_earnings || 0).toFixed(0)}`;
  if (todayEarningsEl && typeof arguments[0]?.today_earnings !== 'undefined') {
    todayEarningsEl.textContent = `₱${Number(arguments[0].today_earnings || 0).toFixed(0)}`;
  }
}

function updateAvailableOrdersCount(availableOrders) {
  const countElement = document.getElementById('availableOrdersCount');
  const loadingElement = document.getElementById('availableOrdersLoading');
  if (countElement) {
    countElement.textContent = availableOrders;
    // Hide loading indicator
    if (loadingElement) loadingElement.style.display = 'none';
    // Add pulse animation if there are available orders
    if (availableOrders > 0) {
      countElement.style.animation = 'pulse 2s infinite';
    } else {
      countElement.style.animation = 'none';
    }
  }
}

async function refreshFromServer() {
  // Show loading indicators
  document.getElementById('totalDeliveriesLoading').style.display = 'block';
  document.getElementById('activeDeliveriesLoading').style.display = 'block';
  document.getElementById('totalEarningsLoading').style.display = 'block';
  document.getElementById('todayEarningsLoading').style.display = 'block';
  document.getElementById('availableOrdersLoading').style.display = 'block';
  document.getElementById('recentDeliveriesLoading').style.display = 'block';

  try {
    const [statsRes, recentRes] = await Promise.all([
      fetch('/api/rider/stats', { credentials: 'same-origin' }),
      fetch('/api/rider/recent-deliveries', { credentials: 'same-origin' }),
    ]);
    if (statsRes.ok) {
      const stats = await statsRes.json();
      updateDashboardStats(stats);
      updateAvailableOrdersCount(stats.available_orders || 0);
    }
    if (recentRes.ok) {
      const recent = await recentRes.json();
      updateRecentDeliveries(Array.isArray(recent) ? recent : []);
    }
  } catch (err) {
    // Silently fail to avoid blocking UI; could add console.warn
  }
}

function updateRecentDeliveries(items = []) {
  const wrap = document.getElementById('recentDeliveriesWrap');
  const empty = document.getElementById('recentDeliveriesEmpty');
  const tbody = document.getElementById('recentDeliveriesBody');
  const loading = document.getElementById('recentDeliveriesLoading');
  if (!wrap || !empty || !tbody) return;

  // Hide loading indicator
  if (loading) loading.style.display = 'none';

  if (!items.length) {
    wrap.style.display = 'none';
    empty.style.display = '';
    tbody.innerHTML = '';
    return;
  }

  const rows = items.map(o => {
    const order = `#${(o.order_no || o.order_id)}`;
    const customer = o.full_name || 'Customer';
    const itemsCount = Number(o.total_items || 0);
    const total = Number(o.total_amount || 0).toFixed(2);
    const date = o.created_at || '';
    return `
      <tr>
        <td class="col-order">${order}</td>
        <td class="col-customer">${escapeHtml(customer)}</td>
        <td class="col-items">${itemsCount}</td>
        <td class="col-total">₱${total}</td>
        <td class="col-date">${escapeHtml(date)}</td>
      </tr>
    `;
  }).join('');

  tbody.innerHTML = rows;
  empty.style.display = 'none';
  wrap.style.display = '';
}

function escapeHtml(s) {
  return String(s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

// Local fallback functions removed in favor of backend stats


function goToOrders() {
  // Redirect to Flask route for orders page
  window.location.href = '/rider/orders';
}

// Add CSS for pulse animation
const style = document.createElement('style');
style.textContent = `
  @keyframes pulse {
    0%, 100% { 
      transform: scale(1);
      opacity: 1;
    }
    50% { 
      transform: scale(1.1);
      opacity: 0.8;
    }
  }
`;
document.head.appendChild(style);
