// Seller Account Settings Menu Navigation
document.addEventListener('DOMContentLoaded', function() {
  // Get all menu items
  const menuItems = document.querySelectorAll('.menu-item');
  
  // Highlight active menu item based on current page
  const currentPath = window.location.pathname;
  
  menuItems.forEach(item => {
    const href = item.getAttribute('href');
    
    if (!href) return;
    
    // Extract the route from href
    const isDashboard = currentPath.includes('/seller/dashboard') && href.includes('seller_dashboard');
    const isOrders = currentPath.includes('/seller/orders') && href.includes('seller_orders');
    const isProducts = currentPath.includes('/seller/products') && href.includes('seller_products');
    const isReviews = currentPath.includes('/seller/reviews') && href.includes('seller_reviews');
    const isEarnings = currentPath.includes('/seller/earnings') && href.includes('seller_earnings');
    const isSettings = currentPath.includes('/seller/settings') && href.includes('seller_settings');
    
    // Add or remove active class
    if (isDashboard || isOrders || isProducts || isReviews || isEarnings || isSettings) {
      item.classList.add('is-active');
    } else {
      item.classList.remove('is-active');
    }
  });
});
