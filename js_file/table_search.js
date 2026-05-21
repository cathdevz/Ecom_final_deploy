// Table Search Functionality
document.addEventListener('DOMContentLoaded', function() {
  const searchInput = document.querySelector('.search input');
  if (!searchInput) return;

  // Determine which type of table we're on and get the appropriate rows
  const getTableRows = () => {
    // For seller orders and rider orders
    const orderTableContainer = document.querySelector('.order-table-container');
    if (orderTableContainer) {
      const ordersList = orderTableContainer.querySelector('.orders-list');
      if (ordersList) {
        return Array.from(ordersList.querySelectorAll('.order-row'));
      }
      return Array.from(orderTableContainer.querySelectorAll('.order-row'));
    }

    // For seller products
    const productTableContainer = document.querySelector('.product-table-container');
    if (productTableContainer) {
      const productTableBody = productTableContainer.querySelector('.product-table-body');
      if (productTableBody) {
        return Array.from(productTableBody.querySelectorAll('.product-table-row'));
      }
    }

    // For seller reviews
    const reviewsPage = document.querySelector('.reviews-page');
    if (reviewsPage) {
      const tableBody = reviewsPage.querySelector('.table-body');
      if (tableBody) {
        return Array.from(tableBody.querySelectorAll('.row'));
      }
    }

    return [];
  };

  // Search functionality
  searchInput.addEventListener('input', function(e) {
    const searchTerm = e.target.value.toLowerCase().trim();
    const rows = getTableRows();

    if (!searchTerm) {
      // Show all rows if search is empty
      rows.forEach(row => {
        row.style.display = '';
      });
      return;
    }

    rows.forEach(row => {
      // Get all text content from the row
      const rowText = row.textContent.toLowerCase();
      
      // Show row if it matches search term
      if (rowText.includes(searchTerm)) {
        row.style.display = '';
      } else {
        row.style.display = 'none';
      }
    });
  });

  // Clear search on Escape key
  searchInput.addEventListener('keydown', function(e) {
    if (e.key === 'Escape') {
      this.value = '';
      this.dispatchEvent(new Event('input'));
    }
  });
});
