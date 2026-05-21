// Super Admin Shared Functions and Data
let currentCommissionRate = 5.0; // Default 5% commission

// Sample data for demonstration
const sampleData = {
  sellers: {
    pending: [
      {
        id: 'SELL001',
        name: 'Juan Dela Cruz',
        businessName: 'Juan\'s Electronics',
        email: 'juan@email.com',
        phone: '09123456789',
        registrationDate: '2024-01-15',
        status: 'pending'
      },
      {
        id: 'SELL002',
        name: 'Maria Santos',
        businessName: 'Maria\'s Fashion',
        email: 'maria@email.com',
        phone: '09876543210',
        registrationDate: '2024-01-14',
        status: 'pending'
      },
      {
        id: 'SELL003',
        name: 'Carlos Mendoza',
        businessName: 'Carlos\'s Gadgets',
        email: 'carlos@email.com',
        phone: '09111222333',
        registrationDate: '2024-01-13',
        status: 'pending'
      }
    ],
    approved: [
      {
        id: 'SELL004',
        name: 'Pedro Garcia',
        businessName: 'Pedro\'s Sports',
        email: 'pedro@email.com',
        phone: '09111222333',
        registrationDate: '2024-01-10',
        documents: ['Business Permit', 'Tax ID'],
        status: 'approved'
      }
    ],
    rejected: []
  },
  products: {
    pending: [
      {
        id: 'PROD001',
        name: 'Wireless Headphones',
        seller: 'Juan Dela Cruz',
        category: 'Electronics',
        price: '₱1,500',
        submissionDate: '2024-01-15',
        images: 3,
        status: 'pending'
      },
      {
        id: 'PROD002',
        name: 'Smart Watch',
        seller: 'Maria Santos',
        category: 'Electronics',
        price: '₱3,200',
        submissionDate: '2024-01-14',
        images: 2,
        status: 'pending'
      },
      {
        id: 'PROD003',
        name: 'Bluetooth Speaker',
        seller: 'Carlos Mendoza',
        category: 'Electronics',
        price: '₱1,400',
        submissionDate: '2024-01-13',
        images: 4,
        status: 'pending'
      }
    ],
    approved: [
      {
        id: 'PROD004',
        name: 'Gaming Mouse',
        seller: 'Pedro Garcia',
        category: 'Electronics',
        price: '₱800',
        submissionDate: '2024-01-10',
        images: 2,
        status: 'approved'
      }
    ],
    rejected: []
  },
  riders: {
    pending: [
      {
        id: 'RIDE001',
        name: 'Carlos Mendoza',
        email: 'carlos@email.com',
        phone: '09123456789',
        vehicleType: 'Motorcycle',
        licenseNumber: 'L123456789',
        registrationDate: '2024-01-15',
        status: 'pending'
      },
      {
        id: 'RIDE002',
        name: 'Ana Rodriguez',
        email: 'ana@email.com',
        phone: '09876543210',
        vehicleType: 'Bicycle',
        licenseNumber: 'L987654321',
        registrationDate: '2024-01-14',
        status: 'pending'
      }
    ],
    approved: [
      {
        id: 'RIDE003',
        name: 'Miguel Torres',
        email: 'miguel@email.com',
        phone: '09111222333',
        vehicleType: 'Motorcycle',
        licenseNumber: 'L555666777',
        registrationDate: '2024-01-10',
        status: 'approved'
      }
    ],
    rejected: []
  },
  customers: {
    all: [
      {
        id: 'CUST001',
        name: 'Luis Martinez',
        email: 'luis@email.com',
        phone: '09123456789',
        registrationDate: '2024-01-15',
        totalOrders: 5,
        violations: 0,
        status: 'active'
      },
      {
        id: 'CUST002',
        name: 'Elena Cruz',
        email: 'elena@email.com',
        phone: '09876543210',
        registrationDate: '2024-01-14',
        totalOrders: 12,
        violations: 2,
        status: 'active'
      },
      {
        id: 'CUST003',
        name: 'Roberto Silva',
        email: 'roberto@email.com',
        phone: '09111222333',
        registrationDate: '2024-01-10',
        totalOrders: 8,
        violations: 3,
        status: 'banned'
      },
      {
        id: 'CUST004',
        name: 'Sofia Lopez',
        email: 'sofia@email.com',
        phone: '09444555666',
        registrationDate: '2024-01-12',
        totalOrders: 3,
        violations: 1,
        status: 'active'
      }
    ],
    active: [],
    banned: []
  },
  commissions: [
    {
      id: 'COMM001',
      transactionId: 'TXN001',
      seller: 'Pedro Garcia',
      customer: 'Luis Martinez',
      product: 'Gaming Mouse',
      saleAmount: '₱800',
      commission: '₱40',
      date: '2024-01-15',
      status: 'paid'
    },
    {
      id: 'COMM002',
      transactionId: 'TXN002',
      seller: 'Pedro Garcia',
      customer: 'Elena Cruz',
      product: 'Gaming Mouse',
      saleAmount: '₱800',
      commission: '₱40',
      date: '2024-01-14',
      status: 'pending'
    },
    {
      id: 'COMM003',
      transactionId: 'TXN003',
      seller: 'Pedro Garcia',
      customer: 'Sofia Lopez',
      product: 'Gaming Mouse',
      saleAmount: '₱800',
      commission: '₱40',
      date: '2024-01-13',
      status: 'paid'
    }
  ],
  violations: {
    all: [
      {
        id: 'VIOL001',
        userType: 'Customer',
        userName: 'Elena Cruz',
        violationType: 'Late Payment',
        description: 'Failed to pay within 7 days',
        reportedDate: '2024-01-15',
        strikeCount: 2,
        status: 'pending'
      },
      {
        id: 'VIOL002',
        userType: 'Customer',
        userName: 'Roberto Silva',
        violationType: 'Fraudulent Order',
        description: 'Placed fake orders multiple times',
        reportedDate: '2024-01-14',
        strikeCount: 3,
        status: 'resolved'
      },
      {
        id: 'VIOL003',
        userType: 'Customer',
        userName: 'Sofia Lopez',
        violationType: 'Return Abuse',
        description: 'Returned items without valid reason',
        reportedDate: '2024-01-13',
        strikeCount: 1,
        status: 'pending'
      }
    ],
    pending: [],
    resolved: []
  }
};

// Initialize shared functionality
document.addEventListener('DOMContentLoaded', function() {
  categorizeData();
  setupModalEvents();
});

function categorizeData() {
  // Categorize customers
  sampleData.customers.active = sampleData.customers.all.filter(c => c.status === 'active');
  sampleData.customers.banned = sampleData.customers.all.filter(c => c.status === 'banned');
  
  // Categorize violations
  sampleData.violations.pending = sampleData.violations.all.filter(v => v.status === 'pending');
  sampleData.violations.resolved = sampleData.violations.all.filter(v => v.status === 'resolved');
}

function setupModalEvents() {
  // Modal close functionality
  const modal = document.getElementById('detailModal');
  if (modal) {
    const closeBtn = modal.querySelector('.close');
    if (closeBtn) {
      closeBtn.addEventListener('click', () => modal.style.display = 'none');
    }
    window.addEventListener('click', (e) => {
      if (e.target === modal) modal.style.display = 'none';
    });
  }
}

function approveRegistration(type, id) {
  if (confirm(`Are you sure you want to approve this ${type} registration?`)) {
    // Move from pending to approved
    const pendingArray = sampleData[type].pending;
    const approvedArray = sampleData[type].approved;
    
    const itemIndex = pendingArray.findIndex(item => item.id === id);
    if (itemIndex !== -1) {
      const item = pendingArray[itemIndex];
      item.status = 'approved';
      approvedArray.push(item);
      pendingArray.splice(itemIndex, 1);
      
      showNotification(`${type} registration approved successfully!`, 'success');
      return true;
    }
  }
  return false;
}

function rejectRegistration(type, id) {
  if (confirm(`Are you sure you want to reject this ${type} registration?`)) {
    // Move from pending to rejected
    const pendingArray = sampleData[type].pending;
    const rejectedArray = sampleData[type].rejected;
    
    const itemIndex = pendingArray.findIndex(item => item.id === id);
    if (itemIndex !== -1) {
      const item = pendingArray[itemIndex];
      item.status = 'rejected';
      rejectedArray.push(item);
      pendingArray.splice(itemIndex, 1);
      
      showNotification(`${type} registration rejected.`, 'info');
      return true;
    }
  }
  return false;
}

function banUser(type, id) {
  if (typeof window.showBanConfirm === 'function') {
    window.showBanConfirm(
      `Are you sure you want to ban this ${type}? This action cannot be undone.`,
      () => {
        // Find user and ban them
        const user = sampleData.customers.all.find(c => c.id === id);
        if (user) {
          user.status = 'banned';
          categorizeData();
          showNotification(`${type} has been banned due to multiple violations.`, 'warning');
        }
      }
    );
    return true;
  } else {
    // Fallback to native confirm
    if (confirm(`Are you sure you want to ban this ${type}? This action cannot be undone.`)) {
      const user = sampleData.customers.all.find(c => c.id === id);
      if (user) {
        user.status = 'banned';
        categorizeData();
        showNotification(`${type} has been banned due to multiple violations.`, 'warning');
        return true;
      }
    }
    return false;
  }
}

function resolveViolation(id) {
  if (confirm('Are you sure you want to resolve this violation?')) {
    const violation = sampleData.violations.all.find(v => v.id === id);
    if (violation) {
      violation.status = 'resolved';
      categorizeData();
      showNotification('Violation has been resolved.', 'success');
      return true;
    }
  }
  return false;
}

function updateCommissionRate() {
  const newRate = parseFloat(document.getElementById('commission-rate').value);
  if (newRate >= 0 && newRate <= 50) {
    currentCommissionRate = newRate;
    
    // Recalculate all commissions
    sampleData.commissions.forEach(commission => {
      const saleAmount = parseFloat(commission.saleAmount.replace('₱', '').replace(',', ''));
      const newCommission = (saleAmount * newRate / 100).toFixed(2);
      commission.commission = `₱${newCommission}`;
    });
    
    showNotification(`Commission rate updated to ${newRate}%`, 'success');
    return true;
  } else {
    showNotification('Commission rate must be between 0% and 50%', 'error');
    document.getElementById('commission-rate').value = currentCommissionRate;
    return false;
  }
}

function viewDetails(type, id) {
  let item;
  let details = '';
  
  // Find the item
  if (type === 'commission') {
    item = sampleData.commissions.find(c => c.id === id);
  } else if (type === 'violation') {
    item = sampleData.violations.all.find(v => v.id === id);
  } else {
    // Search in all status arrays
    const allItems = [...sampleData[type].pending, ...sampleData[type].approved, ...sampleData[type].rejected];
    item = allItems.find(i => i.id === id);
  }
  
  if (!item) return;
  
  // Generate details based on type
  switch(type) {
    case 'seller':
      details = `
        <h3>Seller Details</h3>
        <p><strong>Name:</strong> ${item.name}</p>
        <p><strong>Business:</strong> ${item.businessName}</p>
        <p><strong>Email:</strong> ${item.email}</p>
        <p><strong>Phone:</strong> ${item.phone}</p>
        <p><strong>Registration Date:</strong> ${item.registrationDate}</p>
        <p><strong>Documents:</strong> ${item.documents.join(', ')}</p>
        <p><strong>Status:</strong> ${item.status}</p>
      `;
      break;
    case 'product':
      details = `
        <h3>Product Details</h3>
        <p><strong>Name:</strong> ${item.name}</p>
        <p><strong>Seller:</strong> ${item.seller}</p>
        <p><strong>Category:</strong> ${item.category}</p>
        <p><strong>Price:</strong> ${item.price}</p>
        <p><strong>Submission Date:</strong> ${item.submissionDate}</p>
        <p><strong>Images:</strong> ${item.images}</p>
        <p><strong>Status:</strong> ${item.status}</p>
      `;
      break;
    case 'rider':
      details = `
        <h3>Rider Details</h3>
        <p><strong>Name:</strong> ${item.name}</p>
        <p><strong>Email:</strong> ${item.email}</p>
        <p><strong>Phone:</strong> ${item.phone}</p>
        <p><strong>Vehicle Type:</strong> ${item.vehicleType}</p>
        <p><strong>License Number:</strong> ${item.licenseNumber}</p>
        <p><strong>Registration Date:</strong> ${item.registrationDate}</p>
        <p><strong>Documents:</strong> ${item.documents.join(', ')}</p>
        <p><strong>Status:</strong> ${item.status}</p>
      `;
      break;
    case 'customer':
      details = `
        <h3>Customer Details</h3>
        <p><strong>Name:</strong> ${item.name}</p>
        <p><strong>Email:</strong> ${item.email}</p>
        <p><strong>Phone:</strong> ${item.phone}</p>
        <p><strong>Registration Date:</strong> ${item.registrationDate}</p>
        <p><strong>Total Orders:</strong> ${item.totalOrders}</p>
        <p><strong>Violations:</strong> ${item.violations}</p>
        <p><strong>Status:</strong> ${item.status}</p>
      `;
      break;
    case 'commission':
      details = `
        <h3>Commission Details</h3>
        <p><strong>Transaction ID:</strong> ${item.transactionId}</p>
        <p><strong>Seller:</strong> ${item.seller}</p>
        <p><strong>Customer:</strong> ${item.customer}</p>
        <p><strong>Product:</strong> ${item.product}</p>
        <p><strong>Sale Amount:</strong> ${item.saleAmount}</p>
        <p><strong>Commission:</strong> ${item.commission}</p>
        <p><strong>Date:</strong> ${item.date}</p>
        <p><strong>Status:</strong> ${item.status}</p>
      `;
      break;
    case 'violation':
      details = `
        <h3>Violation Details</h3>
        <p><strong>User Type:</strong> ${item.userType}</p>
        <p><strong>User Name:</strong> ${item.userName}</p>
        <p><strong>Violation Type:</strong> ${item.violationType}</p>
        <p><strong>Description:</strong> ${item.description}</p>
        <p><strong>Reported Date:</strong> ${item.reportedDate}</p>
        <p><strong>Strike Count:</strong> ${item.strikeCount}/3</p>
        <p><strong>Status:</strong> ${item.status}</p>
      `;
      break;
  }
  
  const modalBody = document.getElementById('modal-body');
  if (modalBody) {
    modalBody.innerHTML = details;
    const modal = document.getElementById('detailModal');
    if (modal) {
      modal.style.display = 'block';
    }
  }
}

function showNotification(message, type = 'info') {
  // Create notification element
  const notification = document.createElement('div');
  notification.className = `notification notification-${type}`;
  notification.innerHTML = `
    <i class="bi bi-${type === 'success' ? 'check-circle' : type === 'error' ? 'exclamation-circle' : type === 'warning' ? 'exclamation-triangle' : 'info-circle'}"></i>
    <span>${message}</span>
  `;
  
  // Add styles
  notification.style.cssText = `
    position: fixed;
    top: 20px;
    right: 20px;
    background: ${type === 'success' ? '#10b981' : type === 'error' ? '#ef4444' : type === 'warning' ? '#f59e0b' : '#3b82f6'};
    color: white;
    padding: 12px 20px;
    border-radius: 8px;
    box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    z-index: 1001;
    display: flex;
    align-items: center;
    gap: 8px;
    font-weight: 500;
    animation: slideIn 0.3s ease;
  `;
  
  // Add to page
  document.body.appendChild(notification);
  
  // Remove after 3 seconds
  setTimeout(() => {
    notification.style.animation = 'slideOut 0.3s ease';
    setTimeout(() => notification.remove(), 300);
  }, 3000);
}

// Add CSS animations
const style = document.createElement('style');
style.textContent = `
  @keyframes slideIn {
    from { transform: translateX(100%); opacity: 0; }
    to { transform: translateX(0); opacity: 1; }
  }
  @keyframes slideOut {
    from { transform: translateX(0); opacity: 1; }
    to { transform: translateX(100%); opacity: 0; }
  }
`;
document.head.appendChild(style);
