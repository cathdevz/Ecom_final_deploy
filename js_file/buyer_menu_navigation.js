// Buyer Account Settings Menu Navigation
document.addEventListener('DOMContentLoaded', function() {
  // Get all menu items
  const menuItems = document.querySelectorAll('.menu-item');
  
  // Highlight active menu item based on current page
  const currentPath = window.location.pathname;
  
  menuItems.forEach(item => {
    const href = item.getAttribute('href');
    
    if (!href) return;
    
    // Extract the route from href (e.g., "/orders/ongoing" from "{{ url_for('ongoing_orders') }}")
    const isOngoing = currentPath.includes('/orders/ongoing') && href.includes('ongoing_orders');
    const isCompleted = currentPath.includes('/orders/completed') && href.includes('completed_orders');
    const isCancelled = currentPath.includes('/orders/cancelled') && href.includes('cancelled_orders');
    const isSettings = currentPath.includes('/buyer/settings') && href.includes('buyer_settings');
    
    // Add or remove active class
    if (isOngoing || isCompleted || isCancelled || isSettings) {
      item.classList.add('is-active');
    } else {
      item.classList.remove('is-active');
    }
  });
  
  // Handle tab buttons for order pages
  const tabButtons = document.querySelectorAll('.tabs .tab');
  
  if (tabButtons.length > 0) {
    tabButtons.forEach(button => {
      button.addEventListener('click', function() {
        // Determine which page to navigate to
        const buttonText = this.textContent.trim();
        let targetUrl = '';
        
        if (buttonText === 'Ongoing') {
          targetUrl = '/orders/ongoing';
        } else if (buttonText === 'Completed') {
          targetUrl = '/orders/completed';
        } else if (buttonText === 'Cancelled') {
          targetUrl = '/orders/cancelled';
        }
        
        // Navigate if URL is determined
        if (targetUrl) {
          window.location.href = targetUrl;
        }
      });
    });
    
    // Highlight active tab based on current page
    tabButtons.forEach(button => {
      const buttonText = button.textContent.trim();
      let isActive = false;
      
      if (buttonText === 'Ongoing' && currentPath.includes('/orders/ongoing')) {
        isActive = true;
      } else if (buttonText === 'Completed' && currentPath.includes('/orders/completed')) {
        isActive = true;
      } else if (buttonText === 'Cancelled' && currentPath.includes('/orders/cancelled')) {
        isActive = true;
      }
      
      if (isActive) {
        button.classList.add('is-active');
      } else {
        button.classList.remove('is-active');
      }
    });
  }
  
  // Handle search functionality
  const searchInput = document.querySelector('.search input');
  
  if (searchInput) {
    searchInput.addEventListener('input', function() {
      const searchTerm = this.value.toLowerCase().trim();
      
      // Find all order cards (they have class 'order-card')
      const orderCards = document.querySelectorAll('.order-card');
      
      orderCards.forEach(card => {
        // Get Order ID from data attribute
        const orderId = card.getAttribute('data-order-id')?.toLowerCase() || '';
        
        // Get Seller Name from .oh-seller element
        const sellerElement = card.querySelector('.oh-seller strong');
        const sellerName = sellerElement ? sellerElement.textContent.toLowerCase() : '';
        
        // Get all Product Names from .oi-name elements
        const productElements = card.querySelectorAll('.oi-name');
        const productNames = Array.from(productElements)
          .map(el => el.textContent.toLowerCase())
          .join(' ');
        
        // Check if search term matches any of these fields
        const matches = 
          searchTerm === '' ||
          orderId.includes(searchTerm) ||
          sellerName.includes(searchTerm) ||
          productNames.includes(searchTerm);
        
        // Show or hide the card
        card.style.display = matches ? '' : 'none';
      });
    });
  }
});
