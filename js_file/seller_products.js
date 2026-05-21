document.addEventListener('DOMContentLoaded', function() {
  console.log('Seller products JavaScript loaded successfully');
  
  // Product tabs (All Products, Live, Sold out, Reviewing, Delisted)
  const productTabs = document.querySelectorAll('.product-tabs .tab');
  if (productTabs && productTabs.length > 0) {
    productTabs.forEach(tab => {
      tab.addEventListener('click', function() {
        productTabs.forEach(t => t.classList.remove('is-active'));
        this.classList.add('is-active');
        const filter = this.dataset.filter || 'all';
        filterRows(filter);
      });
    });
    // Initial filter state
    filterRows('all');
  }

  // Delegate edit/delete clicks
  document.addEventListener('click', function(e) {
    const editBtn = e.target.closest('.btn-edit');
    const deleteBtn = e.target.closest('.btn-delete');
    const restoreBtn = e.target.closest('.btn-restore');
    const destroyBtn = e.target.closest('.btn-destroy');

    if (editBtn) {
      // Don't handle here - let the inline onclick handler in HTML handle it
      // This prevents conflict with the modal functionality
      return;
    }

    if (deleteBtn) {
      e.preventDefault();
      e.stopPropagation();
      const id = deleteBtn.dataset.id;
      console.log('Delete button clicked for product ID:', id);
      openDeleteModal(id);
    }

    if (restoreBtn) {
      e.preventDefault();
      e.stopPropagation();
      const id = restoreBtn.dataset.id;
      console.log('Restore clicked for product ID:', id);
      restoreProduct(id);
    }

    if (destroyBtn) {
      e.preventDefault();
      e.stopPropagation();
      const id = destroyBtn.dataset.id;
      console.log('Destroy clicked for product ID:', id);
      destroyProduct(id);
    }
  });

  // Also add direct event listeners as fallback
  const deleteButtons = document.querySelectorAll('.btn-delete');
  
  // Edit buttons are handled by inline onclick in HTML - don't add listeners here
  
  deleteButtons.forEach(btn => {
    btn.addEventListener('click', function(e) {
      e.preventDefault();
      e.stopPropagation();
      const id = this.dataset.id;
      console.log('Direct delete button click for product ID:', id);
      openDeleteModal(id);
    });
  });

  // Restore buttons
  const restoreButtons = document.querySelectorAll('.btn-restore');
  restoreButtons.forEach(btn => {
    btn.addEventListener('click', function(e) {
      e.preventDefault();
      e.stopPropagation();
      const id = this.dataset.id;
      console.log('Direct restore button click for product ID:', id);
      restoreProduct(id);
    });
  });

  // Destroy buttons
  const destroyButtons = document.querySelectorAll('.btn-destroy');
  destroyButtons.forEach(btn => {
    btn.addEventListener('click', function(e) {
      e.preventDefault();
      e.stopPropagation();
      const id = this.dataset.id;
      console.log('Direct destroy button click for product ID:', id);
      destroyProduct(id);
    });
  });

    // Confirm delete
  const confirmDeleteBtn = document.getElementById('confirmDeleteBtn');
  if (confirmDeleteBtn) {
    confirmDeleteBtn.addEventListener('click', confirmDelete);
  }

  // Add click-outside-to-close for delete modal
  const deleteModal = document.getElementById('deleteModal');
  const deleteModalBackdrop = document.getElementById('deleteModalBackdrop');
  if (deleteModal && deleteModalBackdrop) {
    // Close when clicking on backdrop
    deleteModalBackdrop.addEventListener('click', closeDeleteModal);
    
    // Close when clicking outside modal content (on modal container itself)
    deleteModal.addEventListener('click', (e) => {
      if (e.target === deleteModal) {
        closeDeleteModal();
      }
    });

    // Close with Escape key
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && deleteModal.classList.contains('show')) {
        closeDeleteModal();
      }
    });
  }
});

// Function to handle edit button click
// Note: The actual editProduct() function is defined in seller_products.html
// This is kept for reference only
function openEditModal(id, row) {
  console.log('openEditModal called - this should not be used, use editProduct() instead');
}

let deleteProductId = null;
function openDeleteModal(id) {
  deleteProductId = id;
  const modal = document.getElementById('deleteModal');
  const backdrop = document.getElementById('deleteModalBackdrop');
  if (modal && backdrop) {
    modal.style.display = 'grid';
    backdrop.style.display = 'block';
    setTimeout(() => {
      modal.classList.add('show');
      backdrop.classList.add('show');
    }, 10);
  }
}

async function confirmDelete() {
  if (!deleteProductId) return;
  try {
    const res = await fetch(`/seller/products/${deleteProductId}/delete`, { method: 'POST' });
    if (!res.ok) throw new Error('Delete failed');
    const data = await res.json();
    if (data && data.ok) {
      window.location.reload();
    } else {
      alert('Failed to delete product');
    }
  } catch (err) {
    console.error(err);
    alert('Error deleting product');
  } finally {
    closeDeleteModal();
  }
}

function closeDeleteModal() {
  const modal = document.getElementById('deleteModal');
  const backdrop = document.getElementById('deleteModalBackdrop');
  if (modal && backdrop) {
    modal.classList.remove('show');
    backdrop.classList.remove('show');
    setTimeout(() => {
      modal.style.display = 'none';
      backdrop.style.display = 'none';
    }, 300);
  }
  deleteProductId = null;
}

// Restore archived product
async function restoreProduct(id) {
  if (!id) return;
  
  // Show confirmation dialog
  const confirmed = await showStyledConfirm(
    'Are you sure you want to restore this product? It will be visible on the home page again.',
    'Restore Product'
  );
  
  if (!confirmed) return;
  
  try {
    const res = await fetch(`/seller/products/${id}/restore`, { method: 'POST' });
    if (!res.ok) throw new Error('Restore failed');
    const data = await res.json();
    if (data && data.ok) {
      showStyledAlert('Product restored successfully!', 'Success');
      setTimeout(() => {
        window.location.reload();
      }, 1000);
    } else {
      showStyledAlert('Failed to restore product. Please try again.', 'Error');
    }
  } catch (err) {
    console.error(err);
    showStyledAlert('An error occurred while restoring the product. Please try again.', 'Error');
  }
}

// Permanently delete archived product
async function destroyProduct(id) {
  if (!id) return;
  
  // Show confirmation dialog with warning
  const confirmed = await showStyledConfirm(
    'Are you sure you want to permanently delete this product? This action cannot be undone and all product data will be lost forever.',
    'Permanently Delete Product',
    'Delete',
    'Cancel'
  );
  
  if (!confirmed) return;
  
  try {
    const res = await fetch(`/seller/products/${id}/destroy`, { method: 'POST' });
    if (!res.ok) throw new Error('Permanent delete failed');
    const data = await res.json();
    if (data && data.ok) {
      showStyledAlert('Product permanently deleted.', 'Success');
      setTimeout(() => {
        window.location.reload();
      }, 1000);
    } else {
      showStyledAlert('Failed to permanently delete product. Please try again.', 'Error');
    }
  } catch (err) {
    console.error(err);
    showStyledAlert('An error occurred while deleting the product. Please try again.', 'Error');
  }
}

// Filtering logic for tabs
function filterRows(filter) {
  const rows = document.querySelectorAll('.product-table-row');
  let visibleCount = 0;
  rows.forEach(row => {
    const status = (row.dataset.status || '').toLowerCase();
    const stocks = parseInt(row.dataset.stocks || '0', 10);
    const archived = parseInt(row.dataset.archived || '0', 10) === 1;
    let show = true;
    switch ((filter || 'all').toLowerCase()) {
      case 'live':
        show = status === 'approved' && !archived;
        break;
      case 'soldout':
        show = stocks === 0 && !archived;
        break;
      case 'reviewing':
        show = status !== 'approved' && !archived;
        break;
      case 'delisted':
        show = status === 'rejected' && !archived;
        break;
      case 'trash':
        show = archived === true;
        break;
      case 'all':
      default:
        show = !archived;
    }
    row.style.display = show ? '' : 'none';
    if (show) visibleCount++;
  });
  const emptyState = document.getElementById('filterEmptyState');
  if (emptyState) emptyState.style.display = visibleCount === 0 ? 'flex' : 'none';
}
