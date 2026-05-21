// Seller Product Notification Popup
// Usage: showSellerProductNotification('Product saved successfully!')

function showSellerProductNotification(message, type = 'success') {
  // Remove any existing popups
  const existing = document.querySelector('.seller-product-notification-popup');
  if (existing) existing.remove();
  const existingBackdrop = document.querySelector('.seller-product-notification-backdrop');
  if (existingBackdrop) existingBackdrop.remove();
  
  // Create backdrop
  const backdrop = document.createElement('div');
  backdrop.className = 'seller-product-notification-backdrop';
  document.body.appendChild(backdrop);
  
  // Create popup
  const popup = document.createElement('div');
  popup.className = 'seller-product-notification-popup ' + type;
  
  // Icon SVG based on type
  let iconSvg = '';
  if (type === 'success') {
    iconSvg = '<polyline points="20 6 9 17 4 12"></polyline>';
  } else {
    iconSvg = '<circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line>';
  }
  
  popup.innerHTML = `
    <span class="seller-product-notification-icon">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
        ${iconSvg}
      </svg>
    </span>
    <div class="seller-product-notification-message">${message}</div>
  `;
  document.body.appendChild(popup);
  
  // Show animation
  setTimeout(() => {
    popup.classList.add('show');
    backdrop.classList.add('show');
  }, 10);
  
  // Auto-hide after 1.5 seconds
  setTimeout(() => {
    popup.classList.remove('show');
    backdrop.classList.remove('show');
    setTimeout(() => {
      popup.remove();
      backdrop.remove();
    }, 300);
  }, 1500);
}

// Make it globally available
window.showSellerProductNotification = showSellerProductNotification;

// Also create alias for backward compatibility
window.showSuccessModal = function(title, message) {
  showSellerProductNotification(message || title || 'Operation completed successfully!', 'success');
};

