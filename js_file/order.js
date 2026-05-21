// Handle sidebar menu navigation without changing HTML structure
// Only intercept links that have href="#"; respect real hrefs

document.addEventListener('DOMContentLoaded', function() {
  // Sidebar menu (leave as is)
  const menuLinks = document.querySelectorAll('.menu .menu-item');
  if (menuLinks && menuLinks.length > 0) {
    const resolveTarget = (link) => {
      const icon = link.querySelector('span');
      if (icon && icon.classList.contains('icon-ongoing')) return 'ongoing_orders.html';
      if (icon && icon.classList.contains('icon-completed')) return 'completed_orders.html';
      if (icon && icon.classList.contains('icon-cancelled')) return 'cancelled_orders.html';
      const label = (link.textContent || '').trim().toLowerCase();
      if (label.includes('ongoing')) return 'ongoing_orders.html';
      if (label.includes('completed')) return 'completed_orders.html';
      if (label.includes('cancelled')) return 'cancelled_orders.html';
      return null;
    };
    menuLinks.forEach((link) => {
      const href = link.getAttribute('href');
      if (href && href !== '#') return;
      const target = resolveTarget(link);
      if (!target) return;
      link.addEventListener('click', (event) => {
        event.preventDefault();
        window.location.href = target;
      });
    });
  }

  // Product tabs (All Products, Live, Sold out, Reviewing, Delisted)
  const productTabs = document.querySelectorAll('.product-tabs .tab');
  if (productTabs && productTabs.length > 0) {
    productTabs.forEach(tab => {
      tab.addEventListener('click', function() {
        productTabs.forEach(t => t.classList.remove('is-active'));
        this.classList.add('is-active');
        // Optional: Palitan ang laman ng table dito kung gusto mo
      });
    });
  }
});



