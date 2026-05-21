// Variant editor UI for cart rows
const cartStockCache = {}; // { productId: { productStock: number|null, sizeStocks: {size: number|null} } }

// Show error notification for cart operations
function showCartErrorNotification(message) {
    // Remove any existing error notifications
    const existingError = document.querySelector('.cart-error-notification');
    if (existingError) {
        existingError.remove();
    }

    const notification = document.createElement('div');
    notification.className = 'cart-error-notification';
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: #ff4444;
        color: white;
        padding: 16px 24px;
        border-radius: 8px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        z-index: 10000;
        font-size: 14px;
        font-weight: 500;
        max-width: 400px;
        animation: slideInRight 0.3s ease-out;
    `;
    notification.innerHTML = `
        <div style="display: flex; align-items: center; gap: 12px;">
            <span style="font-size: 20px;">⚠️</span>
            <span>${message}</span>
        </div>
    `;

    document.body.appendChild(notification);

    // Add animation keyframes if not already present
    if (!document.querySelector('#cartErrorNotificationStyles')) {
        const style = document.createElement('style');
        style.id = 'cartErrorNotificationStyles';
        style.textContent = `
            @keyframes slideInRight {
                from {
                    transform: translateX(400px);
                    opacity: 0;
                }
                to {
                    transform: translateX(0);
                    opacity: 1;
                }
            }
        `;
        document.head.appendChild(style);
    }

    // Remove after 4 seconds
    setTimeout(() => {
        notification.style.animation = 'slideInRight 0.3s ease-out reverse';
        setTimeout(() => {
            notification.remove();
        }, 300);
    }, 4000);
}

async function prepareRowStock(row) {
    try {
        if (!row) return;
        const pid = row.getAttribute('data-item-id');
        const size = row.getAttribute('data-size') || '';
        const color = row.getAttribute('data-color') || '';
        if (!pid) return;
        if (!cartStockCache[pid]) {
            const res = await fetch(`/product/options?product_id=${encodeURIComponent(String(pid))}`, { cache: 'no-store', credentials: 'same-origin' });
            const data = await res.json();
            const entry = { productStock: null, sizeStocks: {}, allVariants: [] };
            if (data && data.ok) {
                // First, try to populate from size_options_detail (legacy)
                if (Array.isArray(data.size_options_detail)) {
                    data.size_options_detail.forEach(opt => {
                        const name = String(opt.value || '').trim();
                        const stock = typeof opt.stock === 'number' ? opt.stock : null;
                        if (name) entry.sizeStocks[name] = stock;
                    });
                }
                // Also store all_variants for more detailed lookup
                if (Array.isArray(data.all_variants)) {
                    entry.allVariants = data.all_variants;
                }
                if (typeof data.product_stock === 'number') entry.productStock = data.product_stock;
            }
            cartStockCache[pid] = entry;
        }
        const entry = cartStockCache[pid];
        let cap = 99;
        
        // Try to find stock from all_variants if we have color and size
        if (size && color && Array.isArray(entry.allVariants) && entry.allVariants.length > 0) {
            const variant = entry.allVariants.find(v => 
                (v.size_name || '').toLowerCase() === size.toLowerCase() &&
                (v.color_name || '').toLowerCase() === color.toLowerCase()
            );
            if (variant && typeof variant.stock === 'number') {
                cap = Math.max(0, variant.stock);
            }
        }
        
        // Fallback: try size-only lookup from sizeStocks
        if (cap === 99 && size && Object.prototype.hasOwnProperty.call(entry.sizeStocks, size)) {
            const s = entry.sizeStocks[size];
            if (typeof s === 'number') cap = Math.max(0, s);
        }
        
        // Final fallback: use product-level stock
        if (cap === 99 && typeof entry.productStock === 'number') {
            cap = Math.max(0, entry.productStock);
        }
        
        // If still no stock found, allow up to 99 (no size/color specified)
        if (cap === 99) cap = 99;
        
        row.dataset.cap = String(cap);
        // Clamp current input value if needed
        const input = row.querySelector('.quantity-input');
        if (input) {
            const val = parseInt(input.value || '1', 10) || 1;
            if (val > cap) { input.value = String(cap > 0 ? cap : 1); }
            input.max = String(cap > 0 ? cap : 1);
        }
        // Disable plus if out of stock
        const plus = row.querySelector('.qty-btn.plus');
        if (plus) plus.disabled = cap <= 0;
    } catch {}
}
function initializeVariantUI() {
    // Modal elements
    const modal = document.getElementById('cartVariantModal');
    const dlg = modal ? modal.querySelector('.cvm-dialog') : null;
    const colorWrap = modal ? modal.querySelector('.cvm-color-options') : null;
    const sizeWrap = modal ? modal.querySelector('.cvm-size-options') : null;
    const cancelBtn = modal ? modal.querySelector('.cvm-cancel') : null;
    const confirmBtn = modal ? modal.querySelector('.cvm-confirm') : null;
    const qtyInput = modal ? modal.querySelector('.cvm-qty-input') : null;
    const qtyDec = modal ? modal.querySelector('.cvm-qty-dec') : null;
    const qtyInc = modal ? modal.querySelector('.cvm-qty-inc') : null;
    const qtyHint = modal ? modal.querySelector('.cvm-qty-hint') : null;

    function openModalForKey(key) {
        if (!modal || !dlg) return;
        const row = document.querySelector(`.cart-row[data-item-key="${key}"]`);
        if (!row) return;
        const pid = row.getAttribute('data-item-id');
        dlg.setAttribute('data-item-key', key);
        dlg.setAttribute('data-pid', String(pid || ''));
        if (colorWrap) colorWrap.innerHTML = '';
        if (sizeWrap) sizeWrap.innerHTML = '';
        if (qtyInput) {
            const rowQtyInput = row.querySelector('.quantity-input');
            const currentQty = rowQtyInput ? (parseInt(rowQtyInput.value || '1', 10) || 1) : 1;
            qtyInput.value = String(currentQty);
            qtyInput.min = '1';
        }
        modal.removeAttribute('hidden');

        fetch(`/product/options?product_id=${encodeURIComponent(String(pid || ''))}`, {
            method: 'GET', credentials: 'same-origin', cache: 'no-store'
        })
        .then(r => {
            const ct = r.headers.get('content-type') || '';
            if (ct.includes('application/json')) return r.json();
            return null;
        })
        .then(data => {
            if (!data || data.ok === false) return;
            const allVariants = Array.isArray(data.all_variants) ? data.all_variants : [];
            const currentRowColor = (row.getAttribute('data-color') || '').trim();
            const currentRowSize = (row.getAttribute('data-size') || '').trim();

            function renderSizesForColor(selectedColorRaw) {
                if (!sizeWrap) return;
                sizeWrap.innerHTML = '';

                if (allVariants && allVariants.length) {
                    const selColorUpper = (selectedColorRaw || '').toUpperCase();
                    const currentSizeUpper = currentRowSize.toUpperCase();
                    const colorVariants = allVariants.filter(v => (v.color_name || '').toUpperCase() === selColorUpper);
                    const sizeStock = {};
                    colorVariants.forEach(v => {
                        const sName = (v.size_name || '').toUpperCase();
                        if (!sName) return;
                        if (typeof v.stock === 'number' && v.stock > 0) {
                            sizeStock[sName] = v.stock;
                        }
                    });
                    const sizeNames = Object.keys(sizeStock).sort();
                    if (!sizeNames.length) {
                        const msg = document.createElement('div');
                        msg.className = 'text-muted small';
                        msg.textContent = 'No sizes available for this color';
                        sizeWrap.appendChild(msg);
                        return;
                    }
                    sizeNames.forEach(sizeNameUpper => {
                        const stock = sizeStock[sizeNameUpper];
                        const btn = document.createElement('button');
                        btn.type = 'button';
                        btn.className = 'cvm-size';
                        btn.textContent = `${sizeNameUpper} (${stock})`;
                        btn.disabled = stock <= 0;
                        if (!btn.disabled) {
                            btn.addEventListener('click', () => {
                                sizeWrap.querySelectorAll('button').forEach(b=>b.classList.remove('active'));
                                btn.classList.add('active');
                                // Update quantity input max when size is selected
                                if (qtyInput) {
                                    qtyInput.max = String(stock);
                                    const currentQty = parseInt(qtyInput.value || '1', 10);
                                    if (currentQty > stock) {
                                        qtyInput.value = String(stock);
                                        showCartErrorNotification(`Quantity adjusted to available stock (${stock})`);
                                    }
                                }
                            });
                        }
                        if (currentSizeUpper && sizeNameUpper === currentSizeUpper) {
                            btn.classList.add('active');
                        }
                        sizeWrap.appendChild(btn);
                    });
                    return;
                }

                const list = (data.size_options_detail && data.size_options_detail.length)
                    ? data.size_options_detail
                    : (data.size_options || []).map(v => ({ value: v, stock: null, limited: false }));
                list.forEach(opt => {
                    const btn = document.createElement('button');
                    btn.type = 'button';
                    btn.className = 'cvm-size';
                    const name = String(opt.value).toUpperCase();
                    btn.textContent = typeof opt.stock === 'number' ? `${name} (${opt.stock})` : name;
                    if (typeof opt.stock === 'number' && opt.stock <= 0) { btn.disabled = true; }
                    else {
                        btn.addEventListener('click', () => {
                            sizeWrap.querySelectorAll('button').forEach(b=>b.classList.remove('active'));
                            btn.classList.add('active');
                            // Update quantity input max when size is selected
                            if (qtyInput && typeof opt.stock === 'number') {
                                qtyInput.max = String(opt.stock);
                                const currentQty = parseInt(qtyInput.value || '1', 10);
                                if (currentQty > opt.stock) {
                                    qtyInput.value = String(opt.stock);
                                    showCartErrorNotification(`Quantity adjusted to available stock (${opt.stock})`);
                                }
                            }
                        });
                    }
                    if (currentRowSize && name === currentRowSize.toUpperCase()) {
                        btn.classList.add('active');
                    }
                    sizeWrap.appendChild(btn);
                });
            }

            // Colors (mirror home.js behavior, including active state)
            if (colorWrap) {
                const list = (data.color_options_detail && data.color_options_detail.length)
                    ? data.color_options_detail
                    : (data.color_options || []).map(v => ({ value: v, hex: '', limited: false }));
                const currentColorUpper = currentRowColor.toUpperCase();
                list.forEach(opt => {
                    const btn = document.createElement('button');
                    btn.type = 'button';
                    const hasHex = !!(opt.hex && String(opt.hex).trim());
                    btn.className = hasHex ? 'cvm-color circle' : 'cvm-color';
                    const label = String(opt.value).toUpperCase();
                    btn.textContent = label;
                    if (hasHex) {
                        const hex = String(opt.hex).trim();
                        btn.style.background = hex;
                        try {
                            const n = hex.replace('#','');
                            const r = parseInt(n.slice(0,2),16)||0, g=parseInt(n.slice(2,4),16)||0, b=parseInt(n.slice(4,6),16)||0;
                            const l=0.2126*r+0.7152*g+0.0722*b; btn.style.color = l>160?'#111':'#fff';
                        } catch(_) {}
                    }
                    btn.addEventListener('click', (e) => {
                        e.preventDefault();
                        e.stopPropagation();
                        colorWrap.querySelectorAll('button').forEach(b=>b.classList.remove('active'));
                        btn.classList.add('active');
                        if (allVariants && allVariants.length) {
                            renderSizesForColor(opt.value);
                        }
                    });
                    if (currentColorUpper && label === currentColorUpper) {
                        btn.classList.add('active');
                    }
                    colorWrap.appendChild(btn);
                    if (opt.limited) {
                        const badge = document.createElement('span'); badge.className='cvm-badge limited'; badge.textContent='Limited'; colorWrap.appendChild(badge);
                    }
                });
            }

            // Initial sizes: follow selected color if any, else auto-select first color or show all sizes
            if (sizeWrap) {
                if (allVariants && allVariants.length && colorWrap && colorWrap.querySelectorAll('.cvm-color').length) {
                    if (currentRowColor) {
                        // Use the row's current color
                        renderSizesForColor(currentRowColor);
                    } else {
                        // Auto-select the first available color and render its sizes
                        const firstColorBtn = colorWrap.querySelector('.cvm-color');
                        if (firstColorBtn) {
                            firstColorBtn.classList.add('active');
                            const label = firstColorBtn.textContent.trim();
                            renderSizesForColor(label);
                        } else {
                            // Fallback: render all sizes regardless of color
                            renderSizesForColor('');
                        }
                    }
                } else {
                    // No color variants → render sizes without filtering by color
                    renderSizesForColor('');
                }
            }
        })
        .catch(()=>{});
    }

    // Helper to get current max stock from selected size
    function getModalMaxStock() {
        const activeSizeBtn = sizeWrap ? sizeWrap.querySelector('.cvm-size.active') : null;
        if (activeSizeBtn && !activeSizeBtn.disabled) {
            const text = activeSizeBtn.textContent.trim();
            const match = text.match(/\((\d+)\)/);
            if (match) {
                return parseInt(match[1], 10);
            }
        }
        return 999; // Default high value if no size selected
    }

    // Quantity controls inside variant modal
    if (qtyDec && qtyInput && !qtyDec.hasAttribute('data-handler-attached')) {
        qtyDec.setAttribute('data-handler-attached', 'true');
        qtyDec.addEventListener('click', () => {
            let v = parseInt(qtyInput.value || '1', 10) || 1;
            if (v > 1) {
                v -= 1;
                qtyInput.value = String(v);
            }
        });
    }
    if (qtyInc && qtyInput && !qtyInc.hasAttribute('data-handler-attached')) {
        qtyInc.setAttribute('data-handler-attached', 'true');
        qtyInc.addEventListener('click', () => {
            let v = parseInt(qtyInput.value || '1', 10) || 1;
            const maxStock = getModalMaxStock();
            if (v < maxStock) {
                v += 1;
                qtyInput.value = String(v);
            } else {
                showCartErrorNotification(`Maximum available quantity is ${maxStock}`);
            }
        });
    }
    if (qtyInput && !qtyInput.hasAttribute('data-handler-attached')) {
        qtyInput.setAttribute('data-handler-attached', 'true');
        
        // Real-time validation while typing
        qtyInput.addEventListener('input', () => {
            const maxStock = getModalMaxStock();
            let v = parseInt(qtyInput.value);
            
            // Allow empty or invalid during typing
            if (isNaN(v) || qtyInput.value === '') {
                return;
            }
            
            // Clamp to max immediately
            if (v > maxStock) {
                qtyInput.value = maxStock;
                if (!qtyInput.hasShownModalStockWarning) {
                    showCartErrorNotification(`Maximum available quantity is ${maxStock}`);
                    qtyInput.hasShownModalStockWarning = true;
                    setTimeout(() => { qtyInput.hasShownModalStockWarning = false; }, 2000);
                }
                return;
            }
            
            // Clamp to minimum
            if (v < 1) {
                qtyInput.value = 1;
                return;
            }
        });
        
        qtyInput.addEventListener('change', () => {
            const maxStock = getModalMaxStock();
            let v = parseInt(qtyInput.value || '1', 10);
            if (!Number.isFinite(v) || v < 1) v = 1;
            if (v > maxStock) {
                v = maxStock;
                showCartErrorNotification(`Maximum available quantity is ${maxStock}. Quantity adjusted.`);
            }
            qtyInput.value = String(v);
        });
        
        qtyInput.addEventListener('blur', () => {
            let v = parseInt(qtyInput.value);
            if (isNaN(v) || v < 1) {
                qtyInput.value = '1';
            }
        });
    }

    // Open modal on Change
    document.querySelectorAll('.variant-edit-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            const key = this.getAttribute('data-item-key');
            if (key) openModalForKey(key);
        });
    });

    // Modal cancel
    // Close modal handlers
    if (cancelBtn && modal) {
      cancelBtn.addEventListener('click', () => modal.setAttribute('hidden',''));
    }
    
    // Close modal when clicking outside (on modal backdrop)
    if (modal) {
      modal.addEventListener('click', (e) => {
        // Close if clicking directly on the modal container (not on the dialog)
        if (e.target === modal) {
          modal.setAttribute('hidden', '');
        }
      });
    }

    // Modal confirm -> save using existing flow (mirror home add-to-cart validation)
    if (confirmBtn && modal) confirmBtn.addEventListener('click', function() {
            const key = dlg ? dlg.getAttribute('data-item-key') : '';
            const row = key ? document.querySelector(`.cart-row[data-item-key="${key}"]`) : null;
            if (!row) return;
            const pid = row.getAttribute('data-item-id');
            const oldColor = row.getAttribute('data-color') || '';
            const oldSize = row.getAttribute('data-size') || '';
            const activeColorBtn = colorWrap ? colorWrap.querySelector('.cvm-color.active') : null;
            const activeSizeBtn = sizeWrap ? sizeWrap.querySelector('.cvm-size.active') : null;
            // Get values from button text (already uppercase to match database)
            const color = activeColorBtn ? activeColorBtn.textContent.trim() : '';
            const size = activeSizeBtn ? activeSizeBtn.textContent.trim().split(' ')[0] : '';
            let qtyVal = 1;
            if (qtyInput) {
                const parsed = parseInt(qtyInput.value || '1', 10);
                qtyVal = Number.isFinite(parsed) && parsed > 0 ? parsed : 1;
                qtyInput.value = String(qtyVal);
            }

            // Require color/size when there are variant options, same as home add-to-cart
            const requireColor = colorWrap && colorWrap.querySelectorAll('button').length > 0;
            const requireSize = sizeWrap && sizeWrap.querySelectorAll('button').length > 0;
            if (requireColor && !color.trim()) {
                alert('Please select a color');
                return;
            }
            if (requireSize && !size.trim()) {
                alert('Please select a size');
                return;
            }

            const form = new URLSearchParams();
            form.set('product_id', String(pid || ''));
            form.set('color', color);
            form.set('size', size);
            form.set('old_color', oldColor);
            form.set('old_size', oldSize);

            fetch('/cart/update-variant', {
                method: 'POST',
                headers: {
                    'Accept': 'application/json',
                    'Content-Type': 'application/x-www-form-urlencoded'
                },
                credentials: 'same-origin',
                cache: 'no-store',
                body: form.toString()
            })
            .then(r => {
                const ct = r.headers.get('content-type') || '';
                if (ct.includes('application/json')) return r.json();
                return null;
            })
            .then(data => {
                if (!data || data.ok === false) {
                    alert('Failed to update variant.');
                    return;
                }
                // Update display
                const display = document.querySelector(`.variant-display[data-item-key="${key}"]`);
                if (display) {
                    const parts = [];
                    if (color) parts.push(color);
                    if (size) parts.push(size);
                    display.textContent = parts.length ? parts.join(' / ') : 'None';
                }
                // Update row attributes and related inputs to keep cart state consistent
                if (row) {
                    const newKey = `${pid}:${color || ''}:${size || ''}`;
                    // If another row already has newKey, merge UI: add quantities and remove this row
                    const existing = document.querySelector(`.cart-row[data-item-key="${newKey}"]`);
                    if (existing && existing !== row) {
                        const qtySrc = parseInt(row.querySelector('.quantity-input')?.value || '0', 10) || 0;
                        const qtyTgtEl = existing.querySelector('.quantity-input');
                        const qtyTgt = parseInt(qtyTgtEl?.value || '0', 10) || 0;
                        if (qtyTgtEl) qtyTgtEl.value = String(qtyTgt + qtySrc);
                        row.remove();
                    } else {
                        row.setAttribute('data-color', color);
                        row.setAttribute('data-size', size);
                        row.setAttribute('data-item-key', newKey);
                        // Update select checkbox data attributes
                        const checkbox = row.querySelector('.item-select');
                        if (checkbox) {
                            checkbox.setAttribute('data-color', color);
                            checkbox.setAttribute('data-size', size);
                            checkbox.setAttribute('data-item-key', newKey);
                        }
                        // Update delete form hidden inputs
                        const deleteForm = row.querySelector('form.delete-form');
                        if (deleteForm) {
                            const colorInput = deleteForm.querySelector('input[name="color"]');
                            const sizeInput = deleteForm.querySelector('input[name="size"]');
                            if (colorInput) colorInput.value = color;
                            if (sizeInput) sizeInput.value = size;
                            const deleteBtn = deleteForm.querySelector('.delete-row');
                            if (deleteBtn) {
                                deleteBtn.setAttribute('data-color', color);
                                deleteBtn.setAttribute('data-size', size);
                                deleteBtn.setAttribute('data-item-key', newKey);
                            }
                        }
                        // Recompute row stock cap after variant change
                        prepareRowStock(row);
                    }
                }
                if (pid && qtyVal >= 1) {
                    persistQtyToServer(pid, qtyVal, color, size);
                }
                if (modal) modal.setAttribute('hidden','');
                // Auto-refresh page after variant change
                setTimeout(() => {
                    location.reload();
                }, 500);
            })
            .catch(() => alert('Failed to update variant. Please try again.'));
        });
}
// Function to show empty cart state
function showEmptyCartState() {
    const cartTable = document.querySelector('.cart-table');
    if (!cartTable) return;
    
    const remainingRows = document.querySelectorAll('.cart-row');
    if (remainingRows.length === 0) {
        cartTable.innerHTML = '';
        const emptyState = document.createElement('div');
        emptyState.className = 'empty-cart-message';
        emptyState.innerHTML = `
            <div class="empty-cart-icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
                <circle cx="9" cy="21" r="1"></circle>
                <circle cx="20" cy="21" r="1"></circle>
                <path d="M1 1h4l2.68 13.39a2 2 0 0 0 2 1.61h9.72a2 2 0 0 0 2-1.61L23 6H6"></path>
              </svg>
            </div>
            <h3 class="empty-cart-title">Your cart is empty</h3>
            <p class="empty-cart-subtitle">Looks like you haven't added anything to your cart yet.</p>
            <a href="/home" class="continue-shopping-btn">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <polyline points="15 18l-6-6 6-6"></polyline>
              </svg>
              <span>Continue Shopping</span>
            </a>
        `;
        cartTable.appendChild(emptyState);
        
        // Update header
        const itemCount = document.querySelector('.item-count');
        if (itemCount) itemCount.textContent = '0 Items';
        
        const deleteBtn = document.querySelector('#delete-selected-btn');
        if (deleteBtn) deleteBtn.style.display = 'none';
        
        const selectAllCheckbox = document.querySelector('.select-all-checkbox');
        if (selectAllCheckbox) selectAllCheckbox.checked = false;
    }
}

// Cart functionality
document.addEventListener('DOMContentLoaded', function() {
    console.log('[cart] Initializing cart page');
    
    // Check if cart is empty on page load
    showEmptyCartState();
    
    // Initialize cart functionality
    initializeCart();
    initializeSelectAll();
    initializeCheckout();
    wireDeleteButtons();
    initializeVariantUI();

    // Debug: check if buttons exist after a delay
    setTimeout(() => {
        const buttons = document.querySelectorAll('.delete-row');
        console.log('[cart] Delete buttons found after init:', buttons.length);
        buttons.forEach((btn, i) => {
            console.log(`[cart] Button ${i}:`, btn, 'data-product-id:', btn.getAttribute('data-product-id'));
        });
        updateSelectedCountGlobal();
    }, 100);

    // Make product info clickable to go to product details
    document.querySelectorAll('.product-info').forEach(info => {
        const row = info.closest('.cart-row');
        if (row) {
            const productId = row.getAttribute('data-item-id');
            if (productId) {
                info.style.cursor = 'pointer';
                info.addEventListener('click', function(e) {
                    // Don't navigate if clicking on Change button
                    if (e.target.closest('.variant-edit-btn')) {
                        return;
                    }
                    e.stopPropagation();
                    window.location.href = '/product/' + productId;
                });
            }
        }
    });
});

function initializeCart() {
    // Quantity control handlers with server sync
    const minusButtons = document.querySelectorAll('.qty-btn.minus');
    const plusButtons = document.querySelectorAll('.qty-btn.plus');
    const quantityInputs = document.querySelectorAll('.quantity-input');

    console.log('[cart] Found controls:', { minus: minusButtons.length, plus: plusButtons.length, inputs: quantityInputs.length });
    // Preload caps for each row
    document.querySelectorAll('.cart-row').forEach(row => { prepareRowStock(row); });

    minusButtons.forEach(button => {
        button.addEventListener('click', function(e) {
            e.preventDefault();
            const input = this.nextElementSibling;
            const currentValue = parseInt(input.value) || 1;
            if (currentValue > 1) {
                const newValue = currentValue - 1;
                input.value = newValue;
                const row = this.closest('.cart-row');
                if (row) {
                    const pid = row.getAttribute('data-item-id');
                    const color = row.getAttribute('data-color') || '';
                    const size = row.getAttribute('data-size') || '';
                    console.log('[cart] Minus clicked', { pid, color, size, newValue });
                    persistQtyToServer(pid, newValue, color, size);
                }
            }
        });
    });

    plusButtons.forEach(button => {
        button.addEventListener('click', function(e) {
            e.preventDefault();
            const input = this.previousElementSibling;
            const currentValue = parseInt(input.value) || 1;
            const row = this.closest('.cart-row');
            const cap = row && row.dataset.cap ? parseInt(row.dataset.cap, 10) : 99;
            if (currentValue < cap) {
                const newValue = currentValue + 1;
                input.value = newValue;
                if (row) {
                    const pid = row.getAttribute('data-item-id');
                    const color = row.getAttribute('data-color') || '';
                    const size = row.getAttribute('data-size') || '';
                    console.log('[cart] Plus clicked', { pid, color, size, newValue });
                    persistQtyToServer(pid, newValue, color, size);
                }
            }
        });
    });

    quantityInputs.forEach(input => {
        // Real-time validation while typing
        input.addEventListener('input', function() {
            const row = this.closest('.cart-row');
            const cap = row && row.dataset.cap ? parseInt(row.dataset.cap, 10) : 99;
            let value = parseInt(this.value);
            
            // Allow empty or invalid during typing
            if (isNaN(value) || this.value === '') {
                return;
            }
            
            // Clamp to max immediately
            if (value > cap) {
                this.value = cap;
                // Show notification only once per typing session
                if (!input.hasShownStockWarning) {
                    showCartErrorNotification(`Maximum available quantity is ${cap}`);
                    input.hasShownStockWarning = true;
                    // Reset flag after 2 seconds
                    setTimeout(() => { input.hasShownStockWarning = false; }, 2000);
                }
                return;
            }
            
            // Clamp to minimum
            if (value < 1) {
                this.value = 1;
                return;
            }
        });
        
        input.addEventListener('change', function() {
            let value = parseInt(this.value) || 1;
            const row = this.closest('.cart-row');
            const cap = row && row.dataset.cap ? parseInt(row.dataset.cap, 10) : 99;
            if (value < 1) value = 1;
            if (value > cap) {
                value = cap;
                showCartErrorNotification(`Maximum available quantity is ${cap}. Quantity adjusted.`);
            }
            this.value = value;
            if (row) {
                const pid = row.getAttribute('data-item-id');
                const color = row.getAttribute('data-color') || '';
                const size = row.getAttribute('data-size') || '';
                console.log('[cart] Input changed', { pid, color, size, value });
                persistQtyToServer(pid, value, color, size);
            }
        });
        
        input.addEventListener('blur', function() {
            // Ensure valid value on blur
            let value = parseInt(this.value);
            if (isNaN(value) || value < 1) {
                this.value = 1;
                const row = this.closest('.cart-row');
                if (row) {
                    const pid = row.getAttribute('data-item-id');
                    const color = row.getAttribute('data-color') || '';
                    const size = row.getAttribute('data-size') || '';
                    persistQtyToServer(pid, 1, color, size);
                }
            }
        });
    });

    // Update totals on load
    updateCartTotalsLocal();
    updateCartCountLocal();
}

function initializeSelectAll() {
    const selectAllCheckbox = document.querySelector('.select-all-checkbox');
    const itemCheckboxes = document.querySelectorAll('.item-select');
    const selectedCountElement = document.querySelector('.selected-count');
    const deleteBtn = document.querySelector('#delete-selected-btn');

    if (!selectAllCheckbox) return;

    // Select all toggles all items
    selectAllCheckbox.addEventListener('change', function() {
        const isChecked = this.checked;
        document.querySelectorAll('.item-select').forEach(cb => cb.checked = isChecked);
        updateSelectAllState();
        updateSelectedCountGlobal();
    });

    // Individual item selection
    itemCheckboxes.forEach(checkbox => {
        checkbox.addEventListener('change', function() {
            updateSelectAllState();
            updateSelectedCountGlobal();
        });
    });

    // Delete selected items
    if (deleteBtn) {
        deleteBtn.addEventListener('click', function() {
            const selectedItems = document.querySelectorAll('.item-select:checked');
            if (selectedItems.length === 0) {
                showCartNotification('No items selected', 'error');
                return;
            }
            
            // Show confirmation modal
            showDeleteConfirmation(`Delete ${selectedItems.length} item(s)?`, function() {
                const totalItems = document.querySelectorAll('.item-select').length;
                const rowsToDelete = [];
                
                // Collect rows to delete
                selectedItems.forEach(checkbox => {
                    const row = checkbox.closest('.cart-row');
                    if (row) {
                        rowsToDelete.push(row);
                    }
                });
                
                // Delete each selected item and remove row immediately
                rowsToDelete.forEach(row => {
                    const deleteForm = row.querySelector('form.delete-form');
                    if (deleteForm) {
                        const submitBtn = deleteForm.querySelector('button[type="submit"]');
                        if (submitBtn) {
                            // Remove row from DOM immediately for instant feedback
                            row.style.opacity = '0';
                            row.style.transition = 'opacity 0.3s ease';
                            setTimeout(() => {
                                row.remove();
                                // Check if cart is now empty
                                const remainingRows = document.querySelectorAll('.cart-row');
                                if (remainingRows.length === 0) {
                                    // Show empty state
                                    showEmptyCartState();
                                    updateSelectedCountGlobal();
                                }
                            }, 300);
                            // Submit the delete request
                            submitBtn.click();
                        }
                    }
                });
                
                // Show success notification
                showCartNotification('Items deleted successfully!', 'success');
            });
        });
    }
    
    // Notification function
    function showCartNotification(message, type = 'success') {
        const existing = document.querySelector('.cart-notification-popup');
        if (existing) existing.remove();
        const existingBackdrop = document.querySelector('.cart-notification-backdrop');
        if (existingBackdrop) existingBackdrop.remove();
        
        const backdrop = document.createElement('div');
        backdrop.className = 'cart-notification-backdrop';
        document.body.appendChild(backdrop);
        
        const popup = document.createElement('div');
        popup.className = `cart-notification-popup ${type}`;
        popup.innerHTML = `
          <span class="cart-notification-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
              ${type === 'success' ? '<polyline points="20 6 9 17 4 12"></polyline>' : '<circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line>'}
            </svg>
          </span>
          <div class="cart-notification-message">${message}</div>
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
    
    // Delete confirmation modal
    function showDeleteConfirmation(message, onConfirm) {
        const existing = document.querySelector('.cart-confirm-modal');
        if (existing) existing.remove();
        const existingBackdrop = document.querySelector('.cart-confirm-backdrop');
        if (existingBackdrop) existingBackdrop.remove();
        
        const backdrop = document.createElement('div');
        backdrop.className = 'cart-confirm-backdrop';
        document.body.appendChild(backdrop);
        
        const modal = document.createElement('div');
        modal.className = 'cart-confirm-modal';
        modal.innerHTML = `
          <div class="cart-confirm-content">
            <div class="cart-confirm-header">
              <h2 class="cart-confirm-title">Confirm</h2>
              <button class="cart-confirm-close" aria-label="Close">×</button>
            </div>
            <div class="cart-confirm-body">
              <p class="cart-confirm-message">${message}</p>
            </div>
            <div class="cart-confirm-footer">
              <button class="cart-confirm-cancel">Cancel</button>
              <button class="cart-confirm-ok">Delete</button>
            </div>
          </div>
        `;
        document.body.appendChild(modal);
        
        const closeBtn = modal.querySelector('.cart-confirm-close');
        const cancelBtn = modal.querySelector('.cart-confirm-cancel');
        const okBtn = modal.querySelector('.cart-confirm-ok');
        
        const closeModal = () => {
          modal.classList.remove('show');
          backdrop.classList.remove('show');
          setTimeout(() => {
            modal.remove();
            backdrop.remove();
          }, 300);
        };
        
        closeBtn.addEventListener('click', closeModal);
        cancelBtn.addEventListener('click', closeModal);
        
        // Close when clicking on backdrop
        backdrop.addEventListener('click', closeModal);
        
        // Close when clicking outside modal content
        modal.addEventListener('click', (e) => {
          if (e.target === modal) {
            closeModal();
          }
        });
        
        okBtn.addEventListener('click', () => {
          modal.classList.remove('show');
          backdrop.classList.remove('show');
          setTimeout(() => {
            modal.remove();
            backdrop.remove();
            onConfirm();
          }, 300);
        });
        
        setTimeout(() => {
          modal.classList.add('show');
          backdrop.classList.add('show');
        }, 10);
    }

    function updateSelectAllState() {
        const totalItems = document.querySelectorAll('.item-select').length;
        const checkedItems = document.querySelectorAll('.item-select:checked').length;
        selectAllCheckbox.checked = totalItems > 0 && checkedItems === totalItems;
        selectAllCheckbox.indeterminate = checkedItems > 0 && checkedItems < totalItems;
    }

    // Initial: if select-all is checked, ensure all items are checked
    if (selectAllCheckbox.checked) {
        document.querySelectorAll('.item-select').forEach(cb => cb.checked = true);
    }
    updateSelectAllState();
    if (selectedCountElement) {
        updateSelectedCountGlobal();
    }
}

// Update selected count label and totals based on checked items
function updateSelectedCountGlobal() {
    const selectedCountElement = document.querySelector('.selected-count');
    const deleteBtn = document.querySelector('#delete-selected-btn');
    if (selectedCountElement) {
        const count = document.querySelectorAll('.item-select:checked').length;
        selectedCountElement.textContent = `(${count} selected)`;
        // Toggle checkout button enabled state
        const checkoutBtn = document.querySelector('.checkout-btn');
        if (checkoutBtn) {
            checkoutBtn.disabled = count === 0;
        }
        // Show/hide delete button
        if (deleteBtn) {
            deleteBtn.style.display = count > 0 ? 'block' : 'none';
        }
    }
    // Recalculate totals for selected items only
    updateCartTotalsLocal();
}

function initializeVariationDropdowns() {
    const colorSelects = document.querySelectorAll('.color-select');
    const sizeSelects = document.querySelectorAll('.size-select');
    
    colorSelects.forEach(select => {
        select.addEventListener('change', function() {
            const itemName = this.closest('.product-details').querySelector('h3').textContent;
            const newColor = this.value;
            console.log(`${itemName} color changed to: ${newColor}`);
            // In a real app, this would update the product image and price based on color
        });
    });

    sizeSelects.forEach(select => {
        select.addEventListener('change', function() {
            const itemName = this.closest('.product-details').querySelector('h3').textContent;
            const newSize = this.value;
            console.log(`${itemName} size changed to: ${newSize}`);
            // In a real app, this would update the product price based on size
        });
    });
}

// Removed duplicate initializeSelectAll with delete-selected logic to prevent conflicts

function initializeSwipeDelete() {
    const cartItems = document.querySelectorAll('.cart-item');
    
    cartItems.forEach(item => {
        let startX = 0;
        let currentX = 0;
        let isDragging = false;
        
        const itemContent = item.querySelector('.item-content');
        const deleteBtn = item.querySelector('.delete-btn');
        
        // Touch events for mobile
        itemContent.addEventListener('touchstart', handleStart, { passive: true });
        itemContent.addEventListener('touchmove', handleMove, { passive: true });
        itemContent.addEventListener('touchend', handleEnd);
        
        // Mouse events for desktop
        itemContent.addEventListener('mousedown', handleStart);
        itemContent.addEventListener('mousemove', handleMove);
        itemContent.addEventListener('mouseup', handleEnd);
        itemContent.addEventListener('mouseleave', handleEnd);
        
        function handleStart(e) {
            isDragging = true;
            startX = e.type === 'mousedown' ? e.clientX : e.touches[0].clientX;
            itemContent.style.transition = 'none';
        }
        
        function handleMove(e) {
            if (!isDragging) return;
            
            e.preventDefault();
            currentX = (e.type === 'mousemove' ? e.clientX : e.touches[0].clientX) - startX;
            
            // Only allow left swipe
            if (currentX < 0 && currentX > -100) {
                itemContent.style.transform = `translateX(${currentX}px)`;
            }
        }
        
        function handleEnd() {
            if (!isDragging) return;
            isDragging = false;
            
            itemContent.style.transition = 'transform 0.3s ease';
            
            if (currentX < -40) {
                // Swipe threshold reached - show delete
                item.classList.add('swiped');
                itemContent.style.transform = 'translateX(-80px)';
            } else {
                // Return to original position
                item.classList.remove('swiped');
                itemContent.style.transform = 'translateX(0)';
            }
            
            currentX = 0;
        }
        
        // Delete button functionality
        deleteBtn.addEventListener('click', function() {
            const itemName = item.querySelector('h3').textContent;
            if (confirm(`Are you sure you want to remove ${itemName} from your cart?`)) {
                removeCartItemWithAnimation(item);
            }
        });
        
        // Click outside to close swipe
        document.addEventListener('click', function(e) {
            if (!item.contains(e.target)) {
                item.classList.remove('swiped');
                itemContent.style.transform = 'translateX(0)';
            }
        });
    });
}

function removeCartItemWithAnimation(cartItem) {
    // Add fade out animation
    cartItem.style.opacity = '0';
    cartItem.style.transform = 'translateX(-100%)';
    cartItem.style.transition = 'all 0.3s ease';
    
    setTimeout(() => {
        cartItem.remove();
        updateCartTotals();
        updateCartCount();
        
        // Show empty cart message if no items left
        const remainingItems = document.querySelectorAll('.cart-item');
        if (remainingItems.length === 0) {
            showEmptyCartMessage();
        }
    }, 300);
}

function updateCartTotalsLocal() {
    const cartRows = document.querySelectorAll('.cart-row');
    let selectedSubtotal = 0;
    
    cartRows.forEach(row => {
        const itemCheckbox = row.querySelector('.item-select');
        // Only calculate if checkbox is checked
        if (itemCheckbox && itemCheckbox.checked) {
            const priceSpan = row.querySelector('.col-price > span:first-child');
            const quantityInput = row.querySelector('.quantity-input');
            
            if (priceSpan && quantityInput) {
                const priceText = priceSpan.textContent.replace('₱', '').replace(',', '').trim();
                const price = parseFloat(priceText) || 0;
                const quantity = parseInt(quantityInput.value) || 0;
                const itemTotal = price * quantity;
                
                selectedSubtotal += itemTotal;
            }
        }
    });
    
    // Update summary to show only selected items total (0 if none selected)
    const summaryElement = document.querySelector('.summary-line span:last-child');
    if (summaryElement) {
        summaryElement.textContent = '₱' + selectedSubtotal.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    }
    
    // Update total cost (show only selected items total, 0 if none selected)
    const totalCostElement = document.querySelector('.total-cost span:last-child');
    if (totalCostElement) {
        totalCostElement.textContent = '₱' + selectedSubtotal.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    }
    
    console.log('[cart] updateCartTotalsLocal: selectedSubtotal=' + selectedSubtotal);
}

function updateCartCountLocal() {
    const cartRows = document.querySelectorAll('.cart-row');
    let totalItems = 0;
    
    cartRows.forEach(row => {
        const quantityInput = row.querySelector('.quantity-input');
        if (quantityInput) {
            totalItems += parseInt(quantityInput.value) || 0;
        }
    });
    
    const cartCount = document.querySelector('#cart-count') || document.querySelector('.cart-count');
    const itemCount = document.querySelector('.item-count');
    
    if (cartCount) {
        cartCount.textContent = totalItems;
    }
    
    if (itemCount) {
        itemCount.textContent = cartRows.length + ' Items';
    }
}

function showEmptyCartMessage() {
    const cartItems = document.querySelector('.cart-items');
    cartItems.innerHTML = `
        <div class="empty-cart">
            <div class="empty-cart-icon">
                <i class="fas fa-shopping-cart"></i>
            </div>
            <h3>Your cart is empty</h3>
            <p>Looks like you haven't added anything to your cart yet.</p>
            <button class="continue-shopping">
                <i class="fas fa-arrow-left"></i> Continue Shopping
            </button>
        </div>
    `;
    
    // Re-initialize continue shopping button
    const continueBtn = document.querySelector('.continue-shopping');
    if (continueBtn) {
        continueBtn.addEventListener('click', function(e) {
            e.preventDefault();
            alert('Redirecting to shopping page...');
        });
    }
}


function initializeAddToCart() {
    const addToCartButtons = document.querySelectorAll('.add-to-cart-btn');
    
    addToCartButtons.forEach(button => {
        button.addEventListener('click', function() {
            const productCard = this.closest('.product-card');
            const productName = productCard.querySelector('h4').textContent;
            const productPrice = productCard.querySelector('.product-price').textContent;
            
            // Add loading state
            const originalText = this.textContent;
            this.textContent = 'Adding...';
            this.disabled = true;
            
            setTimeout(() => {
                // Simulate adding to cart
                this.textContent = 'Added!';
                this.style.backgroundColor = '#28a745';
                
                // Update cart count
                const cartCount = document.querySelector('#cart-count') || document.querySelector('.cart-count');
                if (cartCount) {
                    const currentCount = parseInt(cartCount.textContent);
                    cartCount.textContent = currentCount + 1;
                }
                
                alert(`${productName} has been added to your cart!`);
                
                setTimeout(() => {
                    this.textContent = originalText;
                    this.style.backgroundColor = '#333';
                    this.disabled = false;
                }, 2000);
            }, 800);
        });
    });
}

function initializeCheckout() {
    const checkoutBtn = document.querySelector('.checkout-btn');
    
    if (checkoutBtn) {
        console.log('Checkout button found, adding click listener');
        checkoutBtn.addEventListener('click', function() {
            // Prevent navigation if no items selected
            const selectedCount = document.querySelectorAll('.item-select:checked').length;
            if (selectedCount === 0) {
                console.log('Checkout blocked: no selected items');
                return;
            }
            // Collect selected composite item keys: product_id:color:size
            const keys = Array.from(document.querySelectorAll('.cart-row'))
                .filter(row => {
                    const cb = row.querySelector('.item-select');
                    return cb && cb.checked;
                })
                .map(row => row.getAttribute('data-item-key'))
                .filter(Boolean);
            const qs = keys.length ? `?selected=${encodeURIComponent(keys.join(','))}` : '';
            console.log('Checkout button clicked, navigating to /checkout' + qs);
            window.location.href = '/checkout' + qs;
        });
        // Initialize disabled state on load
        const selectedCount = document.querySelectorAll('.item-select:checked').length;
        checkoutBtn.disabled = selectedCount === 0;
    } else {
        console.log('Checkout button not found');
    }
}

function initializeHelp() {
    const helpBtn = document.querySelector('.help-btn');
    
    if (helpBtn) {
        helpBtn.addEventListener('click', function() {
            // Simulate opening help/support
            alert('Opening customer support...');
            // In a real application, this would open a help widget or chat
        });
    }
}

// Smooth scrolling for navigation links
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function (e) {
        e.preventDefault();
        const target = document.querySelector(this.getAttribute('href'));
        if (target) {
            target.scrollIntoView({
                behavior: 'smooth',
                block: 'start'
            });
        }
    });
});

// Add loading states for interactive elements
function addLoadingState(element, duration = 1000) {
    const originalText = element.textContent;
    element.textContent = 'Loading...';
    element.disabled = true;
    
    setTimeout(() => {
        element.textContent = originalText;
        element.disabled = false;
    }, duration);
}

// Add hover effects for cart items
document.querySelectorAll('.cart-item').forEach(item => {
    item.addEventListener('mouseenter', function() {
        this.style.backgroundColor = '#f9f9f9';
        this.style.transition = 'background-color 0.3s ease';
    });
    
    item.addEventListener('mouseleave', function() {
        this.style.backgroundColor = 'transparent';
    });
});

// Initialize all functions when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    initializeCheckout();
    initializeHelp();
});

// --- Server sync helpers ---
function persistQtyToServer(productId, qty, color = '', size = '') {
    if (!productId) return;
    
    const form = new URLSearchParams();
    form.set('product_id', String(productId));
    form.set('qty', String(qty));
    if (color) form.set('color', color);
    if (size) form.set('size', size);
    console.log('[cart] Updating qty on server', { productId, qty, color, size });
    
    fetch('/cart/update', {
        method: 'POST',
        headers: {
            'Accept': 'application/json',
            'Content-Type': 'application/x-www-form-urlencoded'
        },
        credentials: 'same-origin',
        cache: 'no-store',
        body: form.toString()
    })
    .then(r => {
        console.log('[cart] Server response status:', r.status);
        const ct = r.headers.get('content-type') || '';
        if (ct.includes('application/json')) return r.json();
        return null;
    })
    .then(data => {
        console.log('[cart] Server response data:', data);
        if (data && data.ok !== false) {
            // Update cart count badge from server
            if (typeof data.cart_count === 'number') {
                const badge = document.querySelector('#cart-count') || document.querySelector('.cart-count');
                if (badge) {
                    badge.textContent = data.cart_count;
                    console.log('[cart] Updated badge to:', data.cart_count);
                }
            }
            
            // Update totals from server if available
            if (typeof data.total === 'number') {
                const totalEl = document.querySelector('.total-cost span:last-child');
                if (totalEl) {
                    totalEl.textContent = '₱' + data.total.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
                }
                const subEl = document.querySelector('.summary-line span:last-child');
                if (subEl) {
                    subEl.textContent = '₱' + data.total.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
                }
            }
            
            // Ensure input reflects server qty
            const selector = `.cart-row[data-item-id="${String(productId)}"][data-color="${color}"][data-size="${size}"]`;
            const row = document.querySelector(selector);
            if (row && typeof data.qty === 'number') {
                const input = row.querySelector('.quantity-input');
                if (input) input.value = data.qty;
                // Refresh stock cap after update to allow multiple edits
                prepareRowStock(row);
            }
            // Recompute totals based on currently selected items
            updateCartTotalsLocal();
        } else {
            // Fallback: recompute locally
            console.log('[cart] No valid server response, using local calculation');
            updateCartTotalsLocal();
            updateCartCountLocal();
        }
    })
    .catch(err => {
        console.error('[cart] Update qty failed:', err);
        // Fallback to local calculation
        updateCartTotalsLocal();
        updateCartCountLocal();
    });
}

function wireDeleteButtons() {
    const deleteButtons = document.querySelectorAll('.delete-row');
    console.log('[cart] Found delete buttons:', deleteButtons.length);

    // Direct binding to each button
    deleteButtons.forEach((btn, index) => {
        console.log(`[cart] Binding delete button ${index}:`, btn, 'Product ID:', btn.getAttribute('data-product-id'));
        btn.addEventListener('click', handleDeleteClick);

        // Add visual feedback
        btn.style.cursor = 'pointer';
    });

    // Also use event delegation as fallback
    const cartTable = document.querySelector('.cart-table');
    if (cartTable) {
        cartTable.addEventListener('click', function(e) {
            const deleteBtn = e.target.closest('.delete-row');
            if (deleteBtn && !deleteBtn.hasAttribute('data-bound')) {
                console.log('[cart] Delete clicked via delegation');
                handleDeleteClick.call(deleteBtn, e);
            }
        });
    }
}

function handleDeleteClick(e) {
    e.preventDefault();
    e.stopPropagation();

    const productId = this.getAttribute('data-product-id');
    const color = this.getAttribute('data-color') || '';
    const size = this.getAttribute('data-size') || '';
    
    console.log('[cart] Delete button clicked! Product ID:', productId, 'Color:', color, 'Size:', size);
    console.log('[cart] Button element:', this);

    if (!productId) {
        console.warn('[cart] No product ID found on button');
        return;
    }

    // Show loading state
    this.innerHTML = '<i class="bi bi-trash"></i>';
    this.disabled = true;

    // Send delete request with variant info
    const form = new URLSearchParams();
    form.set('product_id', String(productId));
    if (color) form.set('color', color);
    if (size) form.set('size', size);

    console.log('[cart] Sending delete request for product:', productId, 'with color:', color, 'size:', size);

    fetch('/cart/remove', {
        method: 'POST',
        headers: {
            'Accept': 'application/json',
            'Content-Type': 'application/x-www-form-urlencoded'
        },
        credentials: 'same-origin',
        cache: 'no-store',
        body: form.toString()
    })
    .then(r => {
        console.log('[cart] Delete response status:', r.status);
        const ct = r.headers.get('content-type') || '';
        if (ct.includes('application/json')) return r.json();
        return null;
    })
    .then(data => {
        console.log('[cart] Delete response data:', data);

        // Remove row from DOM
        const row = document.querySelector(`.cart-row[data-item-id="${String(productId)}"]`);
        if (row) {
            row.remove();
            console.log('[cart] Row removed from DOM');
        } else {
            console.warn('[cart] Could not find row to remove');
        }

        // Update from server response
        if (data && typeof data.cart_count === 'number') {
            const badge = document.querySelector('#cart-count') || document.querySelector('.cart-count');
            if (badge) {
                badge.textContent = data.cart_count;
                console.log('[cart] Badge updated to:', data.cart_count);
            }
        }

        if (data && typeof data.total === 'number') {
            const totalEl = document.querySelector('.total-cost span:last-child');
            if (totalEl) {
                totalEl.textContent = '₱' + data.total.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
            }
            const subEl = document.querySelector('.summary-line span:last-child');
            if (subEl) {
                subEl.textContent = '₱' + data.total.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
            }
        }

        // Update item count label
        updateItemCountLabel();
        updateSelectedCountGlobal();

        // Check if cart is empty
        const remaining = document.querySelectorAll('.cart-row').length;
        console.log('[cart] Remaining items:', remaining);
        if (remaining === 0) {
            showEmptyCartState();
        }
    })
    .catch(err => {
        console.error('[cart] Delete failed:', err);
        // Reset button
        this.innerHTML = '<i class="bi bi-trash"></i>';
        this.disabled = false;
    });
}

function updateItemCountLabel() {
    const itemCountEl = document.querySelector('.item-count');
    if (!itemCountEl) return;
    const rows = document.querySelectorAll('.cart-row');
    itemCountEl.textContent = `${rows.length} Items`;
    console.log('[cart] Item count label updated:', rows.length);
}
