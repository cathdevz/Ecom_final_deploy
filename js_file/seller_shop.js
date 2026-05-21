// STRAVO Home interactions - Clean and Fixed
document.addEventListener('DOMContentLoaded', function() {
  const badge = document.getElementById('cart-count');
  try { window.addEventListener('storage', function(e){ if(e && e.key === 'cart:update'){ window.location.reload(); } }); } catch (_) {}

  // Success message toast (matching product_detail.js style)
  function showSuccessMessage(message) {
    const existing = document.querySelector('.seller-notification-popup');
    if (existing) existing.remove();
    const existingBackdrop = document.querySelector('.seller-notification-backdrop');
    if (existingBackdrop) existingBackdrop.remove();
    
    const backdrop = document.createElement('div');
    backdrop.className = 'seller-notification-backdrop';
    document.body.appendChild(backdrop);
    
    const popup = document.createElement('div');
    popup.className = 'seller-notification-popup success';
    popup.innerHTML = `
      <span class="seller-notification-icon">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
          <polyline points="20 6 9 17 4 12"></polyline>
        </svg>
      </span>
      <div class="seller-notification-message">${message}</div>
    `;
    document.body.appendChild(popup);
    
    setTimeout(() => {
      popup.classList.add('show');
      backdrop.classList.add('show');
    }, 10);
    
    setTimeout(() => {
      popup.classList.remove('show');
      backdrop.classList.remove('show');
      setTimeout(() => {
        popup.remove();
        backdrop.remove();
      }, 300);
    }, 1000);
  }

  function showErrorMessage(message) {
    const existing = document.querySelector('.seller-notification-popup');
    if (existing) existing.remove();
    const existingBackdrop = document.querySelector('.seller-notification-backdrop');
    if (existingBackdrop) existingBackdrop.remove();
    
    const backdrop = document.createElement('div');
    backdrop.className = 'seller-notification-backdrop';
    document.body.appendChild(backdrop);
    
    const popup = document.createElement('div');
    popup.className = 'seller-notification-popup error';
    popup.innerHTML = `
      <span class="seller-notification-icon">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
          <circle cx="12" cy="12" r="10"></circle>
          <line x1="12" y1="8" x2="12" y2="12"></line>
          <line x1="12" y1="16" x2="12.01" y2="16"></line>
        </svg>
      </span>
      <div class="seller-notification-message">${message}</div>
    `;
    document.body.appendChild(popup);
    
    setTimeout(() => {
      popup.classList.add('show');
      backdrop.classList.add('show');
    }, 10);
    
    setTimeout(() => {
      popup.classList.remove('show');
      backdrop.classList.remove('show');
      setTimeout(() => {
        popup.remove();
        backdrop.remove();
      }, 300);
    }, 1000);
  }

  // 1) Add-to-cart with Variant Picker (same structure as product details)
  const variantModal = document.getElementById('variantModal');
  const dialog = variantModal ? variantModal.querySelector('.variant-dialog') : null;
  const colorWrap = variantModal ? variantModal.querySelector('.variant-color-options') : null;
  const sizeWrap = variantModal ? variantModal.querySelector('.variant-size-options') : null;
  const qtyWrap  = variantModal ? variantModal.querySelector('.variant-qty') : null;
  const qtyInput = variantModal ? variantModal.querySelector('.variant-qty-input') : null;
  const decBtn   = variantModal ? variantModal.querySelector('.variant-qty-dec') : null;
  const incBtn   = variantModal ? variantModal.querySelector('.variant-qty-inc') : null;
  const cancelBtn = variantModal ? variantModal.querySelector('.variant-cancel') : null;
  const confirmBtn = variantModal ? variantModal.querySelector('.variant-confirm') : null;

  function openVariantModal(pid, productData = {}) {
    if (!variantModal || !dialog) return;
    dialog.setAttribute('data-pid', String(pid || ''));
    if (colorWrap) colorWrap.innerHTML = '';
    if (sizeWrap) sizeWrap.innerHTML = '';
    
    // Reset selected color label
    const selectedColorSpan = variantModal.querySelector('.variant-selected-color');
    if (selectedColorSpan) {
      selectedColorSpan.textContent = '';
    }
    
    // Populate product preview
    const productImage = variantModal.querySelector('.variant-product-image');
    const productName = variantModal.querySelector('.variant-product-name');
    const productPrice = variantModal.querySelector('.variant-product-price');
    
    if (productImage && productData.image) productImage.src = productData.image;
    if (productName && productData.name) productName.textContent = productData.name;
    if (productPrice && productData.price) productPrice.textContent = productData.price;
    
    // Get quantity controls from template
    const qInput = variantModal.querySelector('.variant-qty-input');
    const qDec = variantModal.querySelector('.variant-qty-dec');
    const qInc = variantModal.querySelector('.variant-qty-inc');
    const qHint = variantModal.querySelector('.variant-qty-hint');
    if (qInput) { qInput.value = '1'; qInput.min = '1'; qInput.max = '1'; }
    // Per-open caches
    let productStock = null;
    const sizeStocks = {};
    function capForCurrentSelection() {
      // Prefer the stock attached to the active size button
      const activeSizeBtn = sizeWrap ? sizeWrap.querySelector('.hp-variant-size.active') : null;
      if (activeSizeBtn) {
        const stockAttr = activeSizeBtn.getAttribute('data-size-stock');
        const stockNum = stockAttr != null ? parseInt(stockAttr, 10) : NaN;
        if (Number.isFinite(stockNum) && stockNum >= 0) {
          return stockNum;
        }
      }
      // Fallback: lookup by size name if needed
      const selSize = activeSizeBtn ? (activeSizeBtn.getAttribute('data-size-name') || '').trim() : '';
      if (selSize && Object.prototype.hasOwnProperty.call(sizeStocks, selSize)) {
        const s = sizeStocks[selSize];
        if (typeof s === 'number') return Math.max(0, s);
      }
      if (typeof productStock === 'number') return Math.max(0, productStock);
      // Fallback when no stock data is available: allow only quantity 1
      return 1;
    }
    function applyCap() {
      const cap = capForCurrentSelection();
      if (qInput) {
        qInput.max = String(Math.max(1, cap));
        let v = parseInt(qInput.value || '1', 10) || 1;
        if (cap <= 0) v = 1; else if (v > cap) v = cap;
        qInput.value = String(v);
      }
      if (qInc) qInc.disabled = cap <= 0;
      if (qHint) qHint.textContent = (typeof cap === 'number') ? `(Max ${cap})` : '';
    }
    // Track if we've shown stock warning to avoid spam
    let hasShownStockWarning = false;

    function hookQtyHandlers() {
      // Only attach handlers if not already attached
      if (qDec && !qDec.hasAttribute('data-handler-attached')) {
        qDec.setAttribute('data-handler-attached', 'true');
        qDec.onclick = () => {
          const v = parseInt((qInput && qInput.value) || '1', 10) || 1;
          if (v > 1 && qInput) {
            qInput.value = String(v - 1);
            // Animate quantity change
            if (qInput) {
              qInput.style.transform = 'scale(1.1)';
              qInput.style.background = '#f0f8ff';
              setTimeout(() => {
                qInput.style.transform = 'scale(1)';
                qInput.style.background = 'white';
              }, 200);
            }
          }
        };
      }
      if (qInc && !qInc.hasAttribute('data-handler-attached')) {
        qInc.setAttribute('data-handler-attached', 'true');
        qInc.onclick = () => {
          const cap = capForCurrentSelection();
          const v = parseInt((qInput && qInput.value) || '1', 10) || 1;
          if (qInput && v < Math.max(1, cap)) {
            qInput.value = String(v + 1);
            // Animate quantity change
            qInput.style.transform = 'scale(1.1)';
            qInput.style.background = '#f0f8ff';
            setTimeout(() => {
              qInput.style.transform = 'scale(1)';
              qInput.style.background = 'white';
            }, 200);
          }
        };
      }
      if (qInput && !qInput.hasAttribute('data-handler-attached')) {
        qInput.setAttribute('data-handler-attached', 'true');
        
        // Real-time validation while typing (matching product_detail.js)
        qInput.addEventListener('input', () => {
          const cap = capForCurrentSelection();
          let parsed = parseInt(qInput.value, 10);
          
          // Allow empty or invalid during typing
          if (Number.isNaN(parsed) || qInput.value === '') {
            return;
          }
          
          // Immediately clamp if exceeds max
          if (parsed > cap) {
            qInput.value = String(cap);
            // Show notification only once per typing session
            if (!hasShownStockWarning) {
              showErrorMessage(`Maximum available quantity is ${cap}`);
              hasShownStockWarning = true;
              // Reset flag after 2 seconds
              setTimeout(() => { hasShownStockWarning = false; }, 2000);
            }
            return;
          }
          
          // Clamp minimum
          if (parsed < 1) {
            qInput.value = '1';
            return;
          }
        });
        
        // Full validation on blur/change
        qInput.addEventListener('blur', () => {
          const cap = capForCurrentSelection();
          let parsed = parseInt(qInput.value, 10);
          
          if (Number.isNaN(parsed)) parsed = 1;
          const clamped = Math.min(Math.max(parsed, 1), cap);
          
          // Show warning if user tried to exceed stock
          if (parsed > cap && !hasShownStockWarning) {
            showErrorMessage(`Maximum available quantity is ${cap}. Quantity adjusted.`);
          }
          
          qInput.value = String(clamped);
        });
        
        qInput.addEventListener('change', applyCap);
        
        qInput.addEventListener('keydown', (event) => {
          if (event.key === 'Enter') {
            applyCap();
            event.preventDefault();
          }
        });
      }
    }
    hookQtyHandlers();
    variantModal.removeAttribute('hidden');

    // Load options from server
    fetch(`/product/options?product_id=${encodeURIComponent(String(pid || ''))}`, {
      method: 'GET',
      credentials: 'same-origin',
      cache: 'no-store'
    })
    .then(r => {
      const ct = r.headers.get('content-type') || '';
      if (ct.includes('application/json')) return r.json();
      return null;
    })
    .then(data => {
      if (!data || data.ok === false) return;
      
      // Store all variant data for filtering
      window.allVariants = data.all_variants || [];
      
      // Render colors
      if (colorWrap) {
        const colorList = (data.color_options_detail && data.color_options_detail.length)
          ? data.color_options_detail
          : (data.color_options || []).map(v => ({ value: v, hex: '', limited: false }));
        colorWrap.innerHTML = '';
        colorList.forEach(opt => {
          const btn = document.createElement('button');
          btn.type = 'button';
          const hasHex = !!(opt.hex && String(opt.hex).trim());
          btn.className = hasHex ? 'hp-variant-color circle' : 'hp-variant-color';
          const label = String(opt.value).toUpperCase();
          btn.textContent = label;
          
          // Store original colors for toggling
          let originalBg = '#fff';
          let originalColor = '#111';
          let originalBorder = '#ddd';
          
          if (hasHex) {
            const hex = String(opt.hex).trim();
            originalBg = hex;
            btn.setAttribute('data-original-bg', hex);
            btn.style.background = hex;
            // pick readable text color based on luminance
            try {
              const nhex = hex.replace('#','');
              const r = parseInt(nhex.substring(0,2), 16) || 0;
              const g = parseInt(nhex.substring(2,4), 16) || 0;
              const b = parseInt(nhex.substring(4,6), 16) || 0;
              const luma = 0.2126*r + 0.7152*g + 0.0722*b; // 0..255
              originalColor = luma > 160 ? '#111' : '#fff';
              btn.style.color = originalColor;
              btn.setAttribute('data-original-color', originalColor);
              btn.style.borderColor = 'rgba(0,0,0,0.2)';
            } catch(_) {}
          }
          
          btn.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            
            // Remove active from all and restore original colors
            colorWrap.querySelectorAll('.hp-variant-color').forEach(b => {
              b.classList.remove('active');
              const origBg = b.getAttribute('data-original-bg');
              const origColor = b.getAttribute('data-original-color');
              if (origBg) {
                b.style.background = origBg;
                b.style.color = origColor || '#111';
                b.style.borderColor = 'transparent';
                b.style.setProperty('--original-bg', origBg);
              } else {
                b.style.background = '';
                b.style.color = '';
                b.style.borderColor = '';
              }
            });
            
            // Add active class and set CSS variable for gradient overlay
            btn.classList.add('active');
            if (hasHex) {
              const hex = String(opt.hex).trim();
              btn.style.setProperty('--original-bg', hex);
            }
            
            // Update selected color label
            const selectedColorSpan = variantModal.querySelector('.variant-selected-color');
            if (selectedColorSpan) {
              selectedColorSpan.textContent = label.toLowerCase();
            }
            
            // Filter sizes based on selected color
            filterSizesByColor(label);
            
            // Update button state after selection
            updateConfirmButtonState();
          });
          colorWrap.appendChild(btn);
          if (opt.limited) {
            const badge = document.createElement('span');
            badge.className = 'variant-badge limited';
            badge.textContent = 'Limited';
            colorWrap.appendChild(badge);
          }
        });
        // Auto-select first color (if any) and show its sizes immediately
        const firstColorBtn = colorWrap.querySelector('.hp-variant-color');
        if (firstColorBtn) {
          firstColorBtn.classList.add('active');
          const firstLabel = firstColorBtn.textContent.trim();
          
          // Update selected color label
          const selectedColorSpan = variantModal.querySelector('.variant-selected-color');
          if (selectedColorSpan && firstLabel) {
            selectedColorSpan.textContent = firstLabel.toLowerCase();
          }
          
          filterSizesByColor(firstLabel);
          updateConfirmButtonState();
        }
      }
      // product-level stock
      if (typeof data.product_stock === 'number') productStock = data.product_stock;
      applyCap();
      
      // Function to filter sizes based on selected color (moved inside to access local variables)
    function filterSizesByColor(selectedColor) {
      if (!sizeWrap || !window.allVariants) return;
      
      // Get variants for the selected color. If no color provided, use all variants
      let variants = Array.isArray(window.allVariants) ? window.allVariants.slice() : [];
      const selectedUpper = (selectedColor || '').toUpperCase();
      if (selectedUpper) {
        variants = variants.filter(v =>
          v.color_name && v.color_name.toUpperCase() === selectedUpper
        );
      }
      
      // Clear current sizes
      sizeWrap.innerHTML = '';
      
      // Size stock cache for this color
      const colorSizeStocks = {};
      
      // Render sizes available for this color
      variants.forEach(variant => {
        if (variant.size_name && variant.stock > 0) {
          colorSizeStocks[variant.size_name] = variant.stock;
        }
      });
      
      // Create size buttons, track first available as default
      let defaultBtn = null;
      Object.keys(colorSizeStocks).sort().forEach(sizeName => {
        const stock = colorSizeStocks[sizeName];
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'hp-variant-size';
        btn.textContent = `${sizeName} (${stock})`;
        btn.setAttribute('data-size-name', sizeName);
        btn.setAttribute('data-size-stock', String(stock));

        btn.addEventListener('click', (e) => {
          e.preventDefault();
          e.stopPropagation();
          sizeWrap.querySelectorAll('.hp-variant-size').forEach(b => b.classList.remove('active'));
          btn.classList.add('active');
          applyCap();
          updateConfirmButtonState();
        });

        sizeWrap.appendChild(btn);
        // Update size stock cache (kept for compatibility)
        sizeStocks[sizeName] = stock;
        if (!defaultBtn && stock > 0) {
          defaultBtn = btn;
        }
      });

      // Auto-select the first available size so max quantity reflects real stock
      if (defaultBtn) {
        defaultBtn.classList.add('active');
        applyCap();
        updateConfirmButtonState();
      }
      
      // If no sizes available for this color, show message
      if (Object.keys(colorSizeStocks).length === 0) {
        const noSizesMsg = document.createElement('div');
        noSizesMsg.className = 'text-muted small';
        noSizesMsg.textContent = 'No sizes available for this color';
        sizeWrap.appendChild(noSizesMsg);
      }
    }
    
    // Update button state after options are loaded
    updateConfirmButtonState();
  })
  .catch(error => {
    console.error('[home.js] AJAX request failed:', error);
  });
}

  // Function to update confirm button state based on selections
  function updateConfirmButtonState() {
    if (!confirmBtn) return;

    const activeColorBtn = variantModal ? variantModal.querySelector('.hp-variant-color.active') : null;
    const activeSizeBtn = variantModal ? variantModal.querySelector('.hp-variant-size.active') : null;

    const color = activeColorBtn ? activeColorBtn.textContent.trim() : '';
    const size = activeSizeBtn ? activeSizeBtn.textContent.trim().split(' ')[0] : '';

    // Check if both required options are selected
    const hasColor = !colorWrap || colorWrap.children.length === 0 || color;
    const hasSize = !sizeWrap || sizeWrap.children.length === 0 || size;

    const canProceed = hasColor && hasSize;

    // Update button appearance
    if (canProceed) {
      confirmBtn.disabled = false;
      confirmBtn.style.opacity = '1';
      confirmBtn.style.cursor = 'pointer';
      confirmBtn.style.background = ''; // Use CSS default
    } else {
      confirmBtn.disabled = true;
      confirmBtn.style.opacity = '0.5';
      confirmBtn.style.cursor = 'not-allowed';
      confirmBtn.style.background = ''; // Use CSS default
    }
  }

  if (cancelBtn && variantModal) {
    cancelBtn.addEventListener('click', () => variantModal.setAttribute('hidden', ''));
  }

  if (confirmBtn && variantModal) {
    confirmBtn.addEventListener('click', async () => {
      const pid = dialog ? dialog.getAttribute('data-pid') : '';

      // Get values from active buttons (same as product_detail.js)
      const activeColorBtn = variantModal ? variantModal.querySelector('.hp-variant-color.active') : null;
      const activeSizeBtn = variantModal ? variantModal.querySelector('.hp-variant-size.active') : null;

      // Get text content from buttons, remove stock count if present
      const color = activeColorBtn ? activeColorBtn.textContent.trim() : '';
      const size = activeSizeBtn ? (activeSizeBtn.getAttribute('data-size-name') || '').trim() : '';

      if (!pid) return;
      const qtyVal = (() => { try { return parseInt((variantModal.querySelector('.variant-qty-input')?.value) || '1', 10) || 1; } catch(_) { return 1; } })();

      // Debug logging
      console.log('[home.js] Add to cart:', { pid, color, size, qty: qtyVal });
      console.log('[home.js] activeColorBtn:', activeColorBtn);
      console.log('[home.js] activeSizeBtn:', activeSizeBtn);

      // Validate that both color and size are selected for products that require them
      if (colorWrap && colorWrap.children.length > 0 && !color) {
        alert('Please select a color');
        return;
      }
      if (sizeWrap && sizeWrap.children.length > 0 && !size) {
        alert('Please select a size');
        return;
      }

      const fd = new FormData();
      fd.set('product_id', String(pid));
      if (color) fd.set('color', color);
      if (size) fd.set('size', size);
      fd.set('qty', String(qtyVal));

      // Debug: show what's being sent
      console.log('[home.js] FormData contents:', {
        product_id: fd.get('product_id'),
        color: fd.get('color'),
        size: fd.get('size'),
        qty: fd.get('qty')
      });

      try {
        // Show loading state on confirm button
        if (confirmBtn) {
          confirmBtn.disabled = true;
          confirmBtn.textContent = 'Adding...';
          confirmBtn.style.opacity = '0.7';
        }

        const res = await fetch('/cart/add', { 
          method: 'POST', 
          headers: { 
            'Accept': 'application/json',
            'Content-Type': 'application/x-www-form-urlencoded'
          },
          credentials: 'same-origin',
          cache: 'no-store',
          body: new URLSearchParams(fd).toString()
        });

        let data = null;
        try {
          const ct = res.headers.get('content-type') || '';
          if (ct.includes('application/json')) {
            data = await res.json();
          }
        } catch (_) {}

        // Reset button state
        if (confirmBtn) {
          confirmBtn.disabled = false;
          confirmBtn.textContent = 'Add to Cart';
          confirmBtn.style.opacity = '1';
        }

        // Check for errors (matching product_detail.js error handling)
        if (data && !data.ok && data.error) {
          // Handle stock-related errors
          if (data.error === 'already_at_max_stock' || data.error === 'exceeds_stock') {
            const errorMsg = data.message || 'Cannot add more items. Stock limit reached.';
            showErrorMessage(errorMsg);
            return;
          }
          // Handle other errors
          showErrorMessage(data.message || 'Failed to add to cart. Please try again.');
          return;
        }

        // Success handling
        if (data && data.ok !== false) {
          // Update cart count badge
          if (badge && typeof data.cart_count !== 'undefined') {
            badge.textContent = data.cart_count;
            badge.style.display = data.cart_count > 0 ? 'block' : 'none';
          }

          // Update localStorage for cross-tab sync
          try { 
            localStorage.setItem('cart:update', String(Date.now())); 
          } catch (_) {}

          // Close modal
          variantModal.setAttribute('hidden', '');

          // Show success message
          showSuccessMessage('Added to cart!');

          // Animate button feedback
          if (confirmBtn) {
            confirmBtn.style.background = 'rgba(255,255,255,0.3)';
            confirmBtn.textContent = 'Added!';
            setTimeout(() => {
              confirmBtn.style.background = '';
              confirmBtn.textContent = 'Add to Cart';
            }, 1500);
          }
        } else {
          // Non-JSON response or other error
          showErrorMessage('Failed to add to cart. Please try again.');
        }
      } catch (error) {
        console.error('[home.js] Add to cart error:', error);
        
        // Reset button state
        if (confirmBtn) {
          confirmBtn.disabled = false;
          confirmBtn.textContent = 'Add to Cart';
          confirmBtn.style.opacity = '1';
        }
        
        showErrorMessage('Failed to add to cart. Please try again.');
      }
    });
  }

  // Add to cart buttons
  document.querySelectorAll('.btn-add-cart').forEach(function(button) {
    button.addEventListener('click', function(e) {
      e.preventDefault();
      e.stopPropagation();
      const pid = button.getAttribute('data-product-id');
      if (!pid) return;
      
      // Get product info from the card
      const card = button.closest('.product-card');
      const productImage = card ? card.querySelector('.card-image img')?.src : '';
      const productName = card ? card.querySelector('.card-title')?.textContent : '';
      const productPrice = card ? card.querySelector('.card-price')?.textContent : '';
      
      openVariantModal(pid, { image: productImage, name: productName, price: productPrice });
    });
  });

  // Auto-apply filters (matching search.html logic)
  const shopSearchInput = document.getElementById('shopSearchInput');
  const categoryFilter = document.getElementById('categoryFilter');
  const minPrice = document.getElementById('minPrice');
  const maxPrice = document.getElementById('maxPrice');
  const productsGrid = document.querySelector('.products-grid');

  function applyFilters() {
    const searchTerm = shopSearchInput ? shopSearchInput.value.toLowerCase().trim() : '';
    const selectedCategory = categoryFilter ? categoryFilter.value : '';
    const minVal = minPrice ? parseFloat(minPrice.value) || 0 : 0;
    const maxVal = maxPrice ? parseFloat(maxPrice.value) || Infinity : Infinity;

    if (productsGrid) {
      const cards = productsGrid.querySelectorAll('.product-card');
      let visibleCount = 0;

      cards.forEach(card => {
        const titleElement = card.querySelector('.card-title');
        const productName = titleElement?.textContent.toLowerCase() || '';
        const cardCategory = card.getAttribute('data-cat') || '';
        const priceText = card.querySelector('.card-price')?.textContent || '';
        const price = parseFloat(priceText.replace('₱', '').replace(',', '')) || 0;

        // Check search
        const matchesSearch = searchTerm === '' || productName.includes(searchTerm);

        // Check category
        const matchesCategory = !selectedCategory || cardCategory === selectedCategory;

        // Check price range
        const matchesPrice = price >= minVal && price <= maxVal;

        if (matchesSearch && matchesCategory && matchesPrice) {
          card.style.display = '';
          visibleCount++;
        } else {
          card.style.display = 'none';
        }
      });

      // Show/hide no results message
      let noResultsMsg = productsGrid.querySelector('.no-results-message');
      if (visibleCount === 0) {
        if (!noResultsMsg) {
          noResultsMsg = document.createElement('div');
          noResultsMsg.className = 'no-results-message';
          noResultsMsg.style.cssText = 'grid-column: 1 / -1; text-align: center; padding: 60px 20px; color: rgba(255,255,255,0.6); font-size: 16px;';
          noResultsMsg.innerHTML = `
            <svg style="width: 64px; height: 64px; margin-bottom: 16px; opacity: 0.3;" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
              <circle cx="11" cy="11" r="8"></circle>
              <path d="m21 21-4.35-4.35"></path>
            </svg>
            <p style="margin: 0; font-weight: 500;">No products found</p>
            <p style="margin: 8px 0 0 0; font-size: 14px; color: rgba(255,255,255,0.5);">Try adjusting your filters</p>
          `;
          productsGrid.appendChild(noResultsMsg);
        }
        noResultsMsg.style.display = 'block';
      } else if (noResultsMsg) {
        noResultsMsg.style.display = 'none';
      }
    }
  }

  // Apply filters on search input change (real-time)
  if (shopSearchInput) {
    shopSearchInput.addEventListener('input', applyFilters);
  }

  // Apply filters on category change
  if (categoryFilter) {
    categoryFilter.addEventListener('change', applyFilters);
  }

  // Apply filters on price input change (real-time)
  if (minPrice) {
    minPrice.addEventListener('input', applyFilters);
  }
  if (maxPrice) {
    maxPrice.addEventListener('input', applyFilters);
  }

  // 8) Quick View popup for product details
  function ensureQuickViewModal() {
    if (document.getElementById('quickViewModal')) return document.getElementById('quickViewModal');
    const wrap = document.createElement('div');
    wrap.id = 'quickViewModal';
    wrap.setAttribute('hidden', '');
    wrap.innerHTML = `
      <div class="qv-backdrop" style="position:fixed;inset:0;background:rgba(0,0,0,.45);backdrop-filter:blur(2px);display:flex;align-items:center;justify-content:center;z-index:1000;">
        <div class="qv-dialog" role="dialog" aria-modal="true" style="width:min(920px,92vw);max-height:88vh;overflow:auto;background:#fff;border-radius:16px;box-shadow:0 20px 60px rgba(0,0,0,.25);">
          <div class="qv-head" style="display:flex;align-items:center;justify-content:space-between;padding:14px 16px;border-bottom:1px solid #eee;">
            <h3 class="qv-title" style="margin:0;font-size:18px;font-weight:600;color:#111;">Product</h3>
            <button type="button" class="qv-close" aria-label="Close" style="border:none;background:#f3f4f6;border-radius:10px;padding:6px 10px;font-weight:600;color:#111;cursor:pointer;">Close</button>
          </div>
          <div class="qv-body" style="display:grid;grid-template-columns:1.2fr 1fr;gap:16px;padding:16px;">
            <div class="qv-media" style="display:flex;gap:10px;flex-wrap:wrap;">
            </div>
            <div class="qv-info" style="display:grid;gap:8px;align-content:start;">
              <div class="qv-price" style="font-size:20px;font-weight:700;color:#111;">₱0.00</div>
              <div class="qv-desc" style="font-size:13px;color:#555;line-height:1.5;max-height:200px;overflow:auto;"></div>
              <div class="qv-variants" style="display:grid;gap:8px;">
                <div class="qv-colors"></div>
                <div class="qv-sizes"></div>
              </div>
            </div>
          </div>
        </div>
      </div>`;
    document.body.appendChild(wrap);
    const close = wrap.querySelector('.qv-close');
    if (close) close.addEventListener('click', () => wrap.setAttribute('hidden',''));
    wrap.addEventListener('click', (e) => { if (e.target === wrap) wrap.setAttribute('hidden',''); });
    return wrap;
  }

  async function openQuickView(productId) {
    const modal = ensureQuickViewModal();
    const dialog = modal.querySelector('.qv-dialog');
    const title = modal.querySelector('.qv-title');
    const media = modal.querySelector('.qv-media');
    const price = modal.querySelector('.qv-price');
    const desc = modal.querySelector('.qv-desc');
    const colorsBox = modal.querySelector('.qv-colors');
    const sizesBox = modal.querySelector('.qv-sizes');
    if (media) media.innerHTML = '<div style="padding:32px;color:#666;">Loading images…</div>';
    if (colorsBox) colorsBox.innerHTML = '';
    if (sizesBox) sizesBox.innerHTML = '';
    try {
      const res = await fetch(`/product/quick-view?product_id=${encodeURIComponent(String(productId))}`, { cache:'no-store', credentials:'same-origin' });
      const data = await res.json();
      if (!data || data.ok === false) throw new Error(data && data.error || 'Failed to load');
      const p = data.product || {};
      if (title) title.textContent = String(p.name || 'Product');
      if (price) price.textContent = `₱${Number(p.price || 0).toLocaleString(undefined,{minimumFractionDigits:2, maximumFractionDigits:2})}`;
      if (desc) desc.textContent = String(p.description || '').trim() || 'No description.';
      if (media) {
        media.innerHTML = (Array.isArray(p.images) && p.images.length)
          ? p.images.map(src => `<img src="${src}" alt="" style="width:140px;height:140px;object-fit:cover;border-radius:10px;border:1px solid #eee;">`).join('')
          : '<div style="padding:32px;color:#666;">No images</div>';
      }
      if (colorsBox) {
        const colors = Array.isArray(p.colors) ? p.colors : [];
        if (colors.length) {
          const chips = colors.map(c => {
            const hex = (c.hex || '').trim();
            const label = (c.value || '').toString();
            const bg = hex ? `background:${hex};` : 'background:#e5e7eb;';
            return `<span title="${label}" style="display:inline-block;width:26px;height:26px;border-radius:50%;border:2px solid #fff;box-shadow:0 0 0 1px #ddd;${bg}"></span>`;
          }).join('');
          colorsBox.innerHTML = `<div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;"><label style="font-weight:600;color:#333;font-size:13px;">Colors:</label>${chips}</div>`;
        }
      }
      if (sizesBox) {
        const sizes = Array.isArray(p.sizes) ? p.sizes : [];
        if (sizes.length) {
          const chips = sizes.map(s => `<span style="display:inline-flex;align-items:center;justify-content:center;padding:4px 8px;border:1px solid #e5e7eb;border-radius:10px;font-size:12px;color:#333;">${s.value} (${s.stock})</span>`).join(' ');
          sizesBox.innerHTML = `<div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;"><label style="font-weight:600;color:#333;font-size:13px;">Sizes:</label>${chips}</div>`;
        }
      }
      modal.removeAttribute('hidden');
      if (dialog) dialog.focus();
    } catch (_) {
      alert('Failed to load product details.');
    }
  }

  // Delegate Quick View triggers: any element with data-quick-view and data-product-id
  document.addEventListener('click', function(e) {
    const trigger = e.target.closest('[data-quick-view][data-product-id]');
    if (!trigger) return;
    e.preventDefault();
    const pid = trigger.getAttribute('data-product-id');
    if (pid) openQuickView(pid);
  });
  // Optional: expose globally for programmatic calls
  window.openQuickView = openQuickView;
  // 2) Optional product image candidates
  document.querySelectorAll('img.product-img[data-srcs]').forEach(function(img) {
    const candidates = (img.getAttribute('data-srcs') || '')
      .split(',')
      .map(s => s.trim())
      .filter(Boolean);
    if (!candidates.length) return;
    let i = 0;
    const tryNext = () => {
      if (i >= candidates.length) return;
      const test = new Image();
      const url = candidates[i++];
      test.onload = () => { img.src = url; };
      test.onerror = tryNext;
      test.src = url;
    };
    img.addEventListener('error', tryNext, { once: true });
    tryNext();
  });

  // 3) Banner Carousel - Single, clean implementation
  document.querySelectorAll('.carousel').forEach((carousel) => {
    const slides = Array.from(carousel.querySelectorAll('.slide'));
    if (!slides.length) return;

    const dotsWrap = carousel.querySelector('.dots');
    const prevBtn = carousel.querySelector('.prev');
    const nextBtn = carousel.querySelector('.next');
    const intervalMs = parseInt(carousel.getAttribute('data-interval') || '4500', 10);

    let index = Math.max(0, slides.findIndex(s => s.classList.contains('is-active')));
    if (index < 0) index = 0;

    // Build dots UI
    const dots = slides.map((_, idx) => {
      const b = document.createElement('button');
      if (idx === index) b.classList.add('is-active');
      b.addEventListener('click', () => goTo(idx));
      if (dotsWrap) dotsWrap.appendChild(b);
      return b;
    });

    function render() {
      slides.forEach((s, idx) => s.classList.toggle('is-active', idx === index));
      dots.forEach((d, idx) => d.classList.toggle('is-active', idx === index));
    }

    function goTo(idx) {
      index = (idx + slides.length) % slides.length;
      render();
      resetTimer();
    }

    function next() { goTo(index + 1); }
    function prev() { goTo(index - 1); }

    if (prevBtn) prevBtn.addEventListener('click', prev);
    if (nextBtn) nextBtn.addEventListener('click', next);

    // Auto-advance with pause on hover
    let timer = null;
    function resetTimer() {
      if (timer) clearInterval(timer);
      timer = setInterval(next, intervalMs);
    }

    carousel.addEventListener('mouseenter', () => {
      if (timer) clearInterval(timer);
    });
    carousel.addEventListener('mouseleave', resetTimer);

    // Touch swipe support
    let touchX = null;
    carousel.addEventListener('touchstart', (e) => {
      touchX = e.changedTouches[0].clientX;
    }, { passive: true });
    carousel.addEventListener('touchend', (e) => {
      if (touchX == null) return;
      const dx = e.changedTouches[0].clientX - touchX;
      if (Math.abs(dx) > 40) {
        dx < 0 ? next() : prev();
      }
      touchX = null;
    }, { passive: true });

    // Start carousel
    render();
    resetTimer();
  });

  // 4) Chat handled by js_file/message_buyer.js to match Cart implementation

  // 5) Toggle: View Collection → reveal more categories
  const viewCollection = document.getElementById('viewCollection');
  const moreCategories = document.getElementById('moreCategories');
  if (viewCollection && moreCategories) {
    viewCollection.addEventListener('click', (e) => {
      e.preventDefault();
      const isHidden = moreCategories.hasAttribute('hidden');
      if (isHidden) {
        moreCategories.removeAttribute('hidden');
        viewCollection.textContent = 'HIDE COLLECTION ↑';
        moreCategories.scrollIntoView({ behavior: 'smooth', block: 'start' });
      } else {
        moreCategories.setAttribute('hidden', '');
        viewCollection.textContent = 'VIEW COLLECTION →';
      }
    });
  }

  // 6) Wishlist heart toggle with API call
  document.querySelectorAll('.btn-wishlist').forEach((btn) => {
    btn.addEventListener('click', async function(e) {
      e.preventDefault();
      e.stopPropagation();
      
      const productId = this.getAttribute('data-product-id');
      if (!productId) return;
      
      try {
        const fd = new FormData();
        fd.set('product_id', productId);
        
        const res = await fetch('/wishlist/toggle', { 
          method: 'POST',
          credentials: 'same-origin',
          body: fd
        });
        
        const data = await res.json();
        console.log('Wishlist API response:', data);
        
        if (data.ok) {
          const isActive = data.is_wishlisted === true;
          
          this.classList.toggle('active', isActive);
          
          const svg = this.querySelector('svg');
          if (svg) {
            if (isActive) {
              svg.setAttribute('fill', 'rgba(150, 150, 150, 0.8)');
              svg.setAttribute('stroke', 'rgba(150, 150, 150, 0.8)');
              const path = svg.querySelector('path');
              if (path) {
                path.setAttribute('fill', 'rgba(150, 150, 150, 0.8)');
                path.setAttribute('stroke', 'rgba(150, 150, 150, 0.8)');
              }
              showSuccessMessage('Added to wishlist!');
            } else {
              svg.setAttribute('fill', '#000000');
              svg.setAttribute('stroke', 'currentColor');
              const path = svg.querySelector('path');
              if (path) {
                path.setAttribute('fill', '#000000');
                path.setAttribute('stroke', 'currentColor');
              }
              showSuccessMessage('Removed from wishlist');
            }
          }
        } else if (data.error === 'unauthorized') {
          showErrorMessage('Please log in to use wishlist');
        } else {
          showErrorMessage(data.message || 'Failed to update wishlist');
        }
      } catch (error) {
        console.error('Wishlist error:', error);
        showErrorMessage('Failed to update wishlist');
      }
    });
  });

  // 7) Category tiles
  // If the tile points to a real URL (e.g., /home?category=Tops), allow default navigation
  // Only intercept and do client-side filtering when it's a hash anchor link.
  document.querySelectorAll('.category-tile[data-targetcat]').forEach((tile) => {
    tile.addEventListener('click', (e) => {
      const href = tile.getAttribute('href') || '';
      if (href.startsWith('/') || href.includes('?category=')) {
        // Allow server-side navigation for proper filtering
        return;
      }
      // Hash-anchor or no href: run legacy client-side filtering if markup supports it
      if (href.startsWith('#')) {
        e.preventDefault();
        const cat = tile.getAttribute('data-targetcat');
        const picks = document.getElementById('picksSection');
        const cards = Array.from(document.querySelectorAll('.picks-grid .card'));
        const matches = cat === 'all' ? cards : cards.filter(c => c.getAttribute('data-cat') === cat);
        cards.forEach(c => {
          const hide = (cat !== 'all') && (c.getAttribute('data-cat') !== cat);
          c.classList.toggle('hidden', hide);
        });
        const first = matches[0];
        if (first) {
          first.scrollIntoView({ behavior: 'smooth', block: 'center' });
          first.classList.add('pulse');
          setTimeout(() => first.classList.remove('pulse'), 1200);
        } else if (picks) {
          picks.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
      }
    });
  });

  
  // Chat button - use event delegation to always work
  document.addEventListener('click', function(e) {
    const chatBtn = e.target.closest('.chat-seller-btn');
    if (!chatBtn) return;
    
    console.log('Chat button clicked!');
    e.preventDefault();
    e.stopPropagation();
    
    const sellerId = chatBtn.getAttribute('data-seller-id');
    console.log('Seller ID:', sellerId);
    
    // Open chat window
    const chatWindow = document.getElementById('chatWindow');
    const chatSidebar = document.querySelector('.chat-sidebar');
    
    if (chatWindow) {
      console.log('Opening chat window');
      // Remove hidden attribute if present
      chatWindow.removeAttribute('hidden');
      chatWindow.classList.add('active', 'expanded');
      chatWindow.style.display = 'flex';
      chatWindow.style.pointerEvents = 'all';
      chatWindow.style.opacity = '1';
      chatWindow.style.transform = 'translateY(0) scale(1)';
    }
    
    if (chatSidebar) {
      console.log('Opening chat sidebar');
      chatSidebar.classList.add('active');
      chatSidebar.style.display = 'flex';
    }
    
    // Load conversation using message_buyer.js function
    if (sellerId && typeof window.openConversation === 'function') {
      setTimeout(() => {
        window.openConversation(sellerId);
      }, 100);
    }
  });
});
