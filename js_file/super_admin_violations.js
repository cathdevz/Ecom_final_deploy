// Super Admin Violation Management Page
let currentStatus = 'all';

document.addEventListener('DOMContentLoaded', function() {
  setupEventListeners();
  loadData('all');
  setupViolationReportForm();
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
      loadData(status);
    });
  });
}

function loadData(status) {
  const tableBody = document.getElementById('violation-table-body');
  if (!tableBody) return;

  const data = sampleData.violations[status] || [];

  if (data.length === 0) {
    tableBody.innerHTML = `
      <div class="empty-state">
        <i class="bi bi-inbox"></i>
        <h3>No ${status} violations found</h3>
        <p>All violations have been processed or no data available.</p>
      </div>
    `;
    return;
  }

  tableBody.innerHTML = '';
  data.forEach(item => {
    const row = createTableRow(item);
    tableBody.appendChild(row);
  });
}

function createTableRow(item) {
  const row = document.createElement('div');
  row.className = 'approval-row';
  row.dataset.id = item.id;

  row.innerHTML = `
    <div>${item.id}</div>
    <div>${item.userType}</div>
    <div>${item.userName}</div>
    <div>${item.violationType}</div>
    <div>${item.description}</div>
    <div>${item.reportedDate}</div>
    <div>${item.strikeCount}/3</div>
    <div class="action-buttons">
      <button class="btn btn-view" onclick="viewDetails('violation', '${item.id}')">View</button>
      ${item.status === 'pending' ? `
        <button class="btn btn-approve" onclick="resolveViolationAction('${item.id}')">Resolve</button>
      ` : ''}
    </div>
  `;

  return row;
}

function resolveViolationAction(id) {
  if (resolveViolation(id)) {
    loadData(currentStatus);
  }
}

function openReportViolationModal() {
  document.getElementById('reportViolationModal').style.display = 'block';
}

function closeReportViolationModal() {
  document.getElementById('reportViolationModal').style.display = 'none';
  document.getElementById('violationReportForm').reset();
}

function setupViolationReportForm() {
  const form = document.getElementById('violationReportForm');
  if (form) {
    form.addEventListener('submit', function(e) {
      e.preventDefault();
      reportViolation();
    });
  }

  // Close modal when clicking outside
  const modal = document.getElementById('reportViolationModal');
  if (modal) {
    modal.addEventListener('click', function(e) {
      if (e.target === modal) {
        closeReportViolationModal();
      }
    });
  }
}

function reportViolation() {
  const userType = document.getElementById('violationUserType').value;
  const userName = document.getElementById('violationUserName').value;
  const violationType = document.getElementById('violationType').value;
  const description = document.getElementById('violationDescription').value;
  const severity = document.getElementById('violationSeverity').value;

  if (!userType || !userName || !violationType || !description) {
    showNotification('Please fill in all required fields', 'error');
    return;
  }

  // Generate new violation ID
  const newId = 'VIOL' + String(sampleData.violations.all.length + 1).padStart(3, '0');
  
  // Create new violation
  const newViolation = {
    id: newId,
    userType: userType,
    userName: userName,
    violationType: violationType,
    description: description,
    severity: severity,
    reportedDate: new Date().toISOString().split('T')[0],
    strikeCount: 1,
    status: 'pending',
    reportedBy: 'Super Admin'
  };

  // Add to violations
  sampleData.violations.all.push(newViolation);
  
  // Update user's violation count if it's a customer
  if (userType === 'Customer') {
    const customer = sampleData.customers.all.find(c => c.name === userName);
    if (customer) {
      customer.violations += 1;
      
      // Auto-ban if 3 violations
      if (customer.violations >= 3) {
        customer.status = 'banned';
        showNotification(`${userName} has been automatically banned due to 3 violations!`, 'warning');
      }
    }
  }

  // Categorize data
  categorizeData();
  
  // Reload table
  loadData(currentStatus);
  
  // Close modal
  closeReportViolationModal();
  
  // Show success message
  showNotification(`Violation reported successfully! Violation ID: ${newId}`, 'success');
}
