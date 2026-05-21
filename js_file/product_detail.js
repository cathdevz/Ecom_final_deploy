// Product Detail Page JavaScript
class ProductDetailPage {
    constructor() {
        this.currentImageIndex = 0;
        this.images = [];
        this.autoRotateInterval = null;
        this.isAutoRotating = true;
        this.selectedColor = '';
        this.selectedSize = '';
        this.quantity = 1;
        this.maxQty = 1;
        this.sizeStocks = {};
        this.productStock = null;
        this.productId = null;
        this.allVariants = [];
        this.variantColors = [];
        this.variantSizesByColor = {};
        this.colorOptionsContainer = null;
        this.sizeOptionsContainer = null;
        this.hasShownStockWarning = false;
        // Reviews state
        this.reviews = [];
        this.reviewsCounts = {1:0,2:0,3:0,4:0,5:0};
        this.reviewsAverage = 0;
        this.reviewsPage = 1;
        this.reviewsPageSize = 6;
        
        this.init();
    }

    // Fetch options to get size-level stocks
    async fetchProductOptions() {
        try {
            if (!this.productId) return;
            const res = await fetch(`/product/options?product_id=${encodeURIComponent(String(this.productId))}`, { cache: 'no-store', credentials: 'same-origin' });
            const data = await res.json();
            if (data && data.ok) {
                this.productStock = typeof data.product_stock === 'number' ? data.product_stock : null;
                this.allVariants = Array.isArray(data.all_variants) ? data.all_variants : [];
                this.buildVariantSizesFromData();
                this.applyVariantOptions(data);
                this.updateMaxQtyForSelection();
            }
        } catch {}
    }

    updateMaxQtyForSelection() {
        let cap = 1;
        if (this.selectedSize && Object.prototype.hasOwnProperty.call(this.sizeStocks, this.selectedSize)) {
            const s = this.sizeStocks[this.selectedSize];
            if (typeof s === 'number') cap = Math.max(0, s);
        } else if (typeof this.productStock === 'number') {
            cap = Math.max(0, this.productStock);
        }
        this.maxQty = Math.max(1, cap);
        const quantityInput = document.getElementById('quantity');
        if (quantityInput) {
            quantityInput.max = String(this.maxQty);
            const v = parseInt(quantityInput.value || '1', 10);
            if (v > this.maxQty) {
                this.quantity = this.maxQty;
                quantityInput.value = String(this.maxQty);
            }
        }
        // If cap is 0 (out of stock), disable increase and add-to-cart/checkout
        const increaseBtn = document.getElementById('increaseQty');
        const addToCartBtn = document.getElementById('addToCartBtn');
        const checkoutBtn = document.getElementById('checkoutBtn');
        const out = (cap <= 0);
        if (increaseBtn) increaseBtn.disabled = out;
        if (addToCartBtn) addToCartBtn.disabled = out;
        if (checkoutBtn) checkoutBtn.disabled = out;
    }

    init() {
        // Build images list from DOM thumbnails first
        this.loadImagesFromDOM();
        this.setupImageCarousel();
        this.setupProductOptions();
        this.setupQuantityControls();
        this.setupAddToCart();
        this.setupWishlist();
        this.startAutoRotation();
        this.setupZoom();
        this.setupCheckout();
        this.setupImageHover();
        // Capture product id and fetch size stocks
        const addToCartBtn = document.getElementById('addToCartBtn');
        const checkoutBtn = document.getElementById('checkoutBtn');
        this.productId = (addToCartBtn && addToCartBtn.getAttribute('data-product-id')) || (checkoutBtn && checkoutBtn.getAttribute('data-product-id')) || null;
        this.fetchProductOptions();
        // Reviews init
        this.loadProductReviews();
    }

    // Image Carousel with Auto-rotation every 0.2 seconds
    setupImageCarousel() {
        this.thumbnails = document.querySelectorAll('.thumbnail');
        // mainImage and detailImage should already be set in init()
        if (!this.mainImage) {
            this.mainImage = document.getElementById('currentImage');
        }
        if (!this.detailImage) {
            this.detailImage = document.getElementById('detailImage');
        }

        // Thumbnail click handlers
        this.thumbnails.forEach((thumbnail, index) => {
            thumbnail.addEventListener('click', () => {
                this.stopAutoRotation();
                this.switchToImage(index);
                // Resume auto-rotation after 3 seconds of inactivity
                setTimeout(() => {
                    if (!this.isAutoRotating) {
                        this.startAutoRotation();
                    }
                }, 3000);
            });
        });

        // Pause auto-rotation on hover
        const imageContainer = document.querySelector('.product-images');
        imageContainer.addEventListener('mouseenter', () => {
            this.stopAutoRotation();
        });

        imageContainer.addEventListener('mouseleave', () => {
            this.startAutoRotation();
        });
    }

    startAutoRotation() {
        if (this.autoRotateInterval) {
            clearInterval(this.autoRotateInterval);
        }
        
        this.isAutoRotating = true;
        // If there are fewer than 2 images, don't rotate
        if (!this.images || this.images.length < 2) return;

        // IMPORTANT: Start from index 0 (primary image that matches home page)
        // Don't immediately switch away from the primary image
        this.currentImageIndex = 0;
        
        this.autoRotateInterval = setInterval(() => {
            // Skip index 0 (main image) when auto-rotating
            if (this.currentImageIndex === 0) {
                this.currentImageIndex = 1;
            } else {
                this.currentImageIndex = (this.currentImageIndex + 1) % this.images.length;
                if (this.currentImageIndex === 0) this.currentImageIndex = 1; // ensure not 0
            }
            this.switchToImage(this.currentImageIndex, true);
            console.log(`Auto-rotating to image ${this.currentImageIndex + 1} of ${this.images.length}`);
        }, 4000); // 4 seconds - more time to view each image
    }

    stopAutoRotation() {
        if (this.autoRotateInterval) {
            clearInterval(this.autoRotateInterval);
            this.autoRotateInterval = null;
        }
        this.isAutoRotating = false;
    }

    switchToImage(index, isAutoRotation = false) {
        if (index === this.currentImageIndex && !isAutoRotation) return;
        
        this.currentImageIndex = index;
        
        // Update active thumbnail
        this.thumbnails.forEach(thumb => thumb.classList.remove('active'));
        this.thumbnails[index].classList.add('active');
        
        // Update progress indicator
        this.updateProgressIndicator(index);
        
        // Smooth image transition
        this.animateImageTransition(this.mainImage, this.images[index].main, () => {
            this.animateImageTransition(this.detailImage, this.images[index].detail);
        });
    }

    updateProgressIndicator(index) {
        const progressBar = document.getElementById('carouselProgress');
        if (progressBar) {
            const translateX = index * 100; // Move 100% for each image (since width is 25%, this creates the sliding effect)
            progressBar.style.transform = `translateX(${translateX}%)`;
        }
    }

    animateImageTransition(imageElement, newSrc, callback) {
        // Create a very smooth crossfade effect
        imageElement.style.transition = 'opacity 0.6s cubic-bezier(0.25, 0.46, 0.45, 0.94), transform 0.6s cubic-bezier(0.25, 0.46, 0.45, 0.94)';
        imageElement.style.opacity = '0.3';
        imageElement.style.transform = 'scale(0.96)';

        // Preload the new image
        const tempImg = new window.Image();
        tempImg.onload = () => {
            // Wait for smoother transition
            setTimeout(() => {
                // Change the source
                imageElement.src = newSrc;

                // Very smooth fade in with scale
                imageElement.style.opacity = '1';
                imageElement.style.transform = 'scale(1)';

                // Trigger callback after transition
                if (typeof callback === 'function') {
                    setTimeout(() => callback(), 600);
                }
            }, 200);
        };
        tempImg.src = newSrc;
    }

    // Checkout Functionality
    setupCheckout() {
        const checkoutBtn = document.getElementById('checkoutBtn');

        if (checkoutBtn) {
            checkoutBtn.addEventListener('click', () => {
                this.handleCheckout();
            });
        }
    }

    async handleCheckout() {
        const checkoutBtn = document.getElementById('checkoutBtn');
        if (!checkoutBtn) return;
        
        // Get selected color and size
        const selectedColorBtn = document.querySelector('.color-option.active');
        const selectedSizeBtn = document.querySelector('.size-option.active');
        
        // Validate that color and size are selected
        if (!selectedColorBtn) {
            alert('Please select a color');
            return;
        }
        if (!selectedSizeBtn) {
            alert('Please select a size');
            return;
        }
        
        checkoutBtn.classList.add('loading');
        checkoutBtn.disabled = true;
        const btnText = checkoutBtn.querySelector('.btn-text');
        if (btnText) btnText.textContent = 'Processing...';
        // Show small toast while proceeding
        try { this.showCheckoutNotification(); } catch (_) {}

        // Redirect to server-side buy-now route with product, qty, color, and size
        const productId = checkoutBtn.getAttribute('data-product-id');
        const qtyInput = document.getElementById('quantity');
        const qty = qtyInput ? parseInt(qtyInput.value || '1', 10) : 1;
        const safeQty = Number.isFinite(qty) && qty > 0 ? qty : 1;
        
        const colorName = selectedColorBtn.getAttribute('data-color-name') || selectedColorBtn.textContent.trim();
        const sizeName = selectedSizeBtn.getAttribute('data-size') || selectedSizeBtn.textContent.trim();
        
        const url = `/buy-now?product_id=${encodeURIComponent(String(productId || ''))}&qty=${encodeURIComponent(String(safeQty))}&color=${encodeURIComponent(colorName)}&size=${encodeURIComponent(sizeName)}`;
        try {
            console.debug('Redirecting to checkout via:', url);
            window.location.assign(url);
        } catch (e) {
            console.error('Redirect failed', e);
            // Fallback: open in same tab
            window.location.href = url;
        }
    }

    showCheckoutNotification() {
        const existing = document.querySelector('.product-notification-popup');
        if (existing) existing.remove();
        const existingBackdrop = document.querySelector('.product-notification-backdrop');
        if (existingBackdrop) existingBackdrop.remove();
        
        const backdrop = document.createElement('div');
        backdrop.className = 'product-notification-backdrop';
        document.body.appendChild(backdrop);
        
        const popup = document.createElement('div');
        popup.className = 'product-notification-popup success';
        popup.innerHTML = `
          <span class="product-notification-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
              <polyline points="20 6 9 17 4 12"></polyline>
            </svg>
          </span>
          <div class="product-notification-message">Proceeding to checkout…</div>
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
        }, 2000);
    }

    // Product Options
    setupProductOptions() {
        this.colorOptionsContainer = document.querySelector('.color-options');
        this.sizeOptionsContainer = document.querySelector('.size-options');

        if (this.colorOptionsContainer) {
            this.colorOptionsContainer.addEventListener('click', (event) => {
                const button = event.target.closest('.color-option');
                if (!button) return;
                event.preventDefault();
                this.activateColorButton(button);
            });
        }

        if (this.sizeOptionsContainer) {
            this.sizeOptionsContainer.addEventListener('click', (event) => {
                const button = event.target.closest('.size-option');
                if (!button || button.disabled) return;
                event.preventDefault();
                this.activateSizeButton(button);
            });
        }

        this.syncInitialVariantSelection();
    }

    syncInitialVariantSelection() {
        const activeColor = this.colorOptionsContainer?.querySelector('.color-option.active');
        if (activeColor) {
            this.selectedColor = this.getButtonColorName(activeColor);
        }
        const activeSize = this.sizeOptionsContainer?.querySelector('.size-option.active');
        if (activeSize) {
            this.selectedSize = this.getButtonSizeName(activeSize);
        }
        this.updateMaxQtyForSelection();
    }

    activateColorButton(button) {
        if (!button) return;
        const container = this.colorOptionsContainer;
        container?.querySelectorAll('.color-option').forEach(btn => btn.classList.remove('active'));
        button.classList.add('active');
        const colorName = this.getButtonColorName(button);
        if (!colorName) return;
        
        // Update color name display (Bonobos style)
        const colorNameDisplay = document.getElementById('selectedColorName');
        if (colorNameDisplay) {
            colorNameDisplay.textContent = colorName;
        }
        
        if (this.selectedColor === colorName) {
            this.renderSizeOptionsForColor(colorName);
            return;
        }
        this.selectedColor = colorName;
        this.selectedSize = '';
        this.renderSizeOptionsForColor(colorName);
    }

    activateSizeButton(button) {
        if (!button) return;
        const container = this.sizeOptionsContainer;
        container?.querySelectorAll('.size-option').forEach(btn => btn.classList.remove('active'));
        button.classList.add('active');
        this.selectedSize = this.getButtonSizeName(button);
        if (this.selectedSize) {
            this.updateMaxQtyForSelection();
        }
    }

    renderColorOptions(colorDetails) {
        if (!this.colorOptionsContainer || !Array.isArray(colorDetails) || colorDetails.length === 0) return;
        const sanitized = colorDetails
            .map(item => {
                const value = this.normalizeVariantString(item.value || item.color_name);
                if (!value) return null;
                return {
                    value,
                    hex: (item.hex || item.color_code || '').trim()
                };
            })
            .filter(Boolean);
        if (sanitized.length === 0) return;
        this.colorOptionsContainer.innerHTML = sanitized
            .map((item, index) => {
                const style = item.hex ? `style="background-color:${item.hex};"` : '';
                const activeClass = index === 0 ? ' active' : '';
                return `<button type="button" class="color-option${activeClass}" data-color-name="${item.value}" ${style}>${item.value}</button>`;
            })
            .join('');
        const firstButton = this.colorOptionsContainer.querySelector('.color-option');
        if (firstButton) {
            this.activateColorButton(firstButton);
        }
    }

    renderSizeOptionsForColor(colorName) {
        if (!this.sizeOptionsContainer) return;
        this.sizeStocks = {};
        this.sizeOptionsContainer.innerHTML = '';
        if (!colorName || !Object.prototype.hasOwnProperty.call(this.variantSizesByColor, colorName)) {
            this.selectedSize = '';
            this.updateMaxQtyForSelection();
            return;
        }
        const entries = Object.entries(this.variantSizesByColor[colorName]).sort((a, b) => a[0].localeCompare(b[0], undefined, { numeric: true }));
        let defaultButton = null;
        entries.forEach(([sizeName, stock]) => {
            this.sizeStocks[sizeName] = stock;
            const button = document.createElement('button');
            button.type = 'button';
            button.className = 'size-option';
            button.setAttribute('data-size', sizeName);
            button.setAttribute('data-stock', String(stock));
            button.textContent = `${sizeName} (${stock})`;
            if (stock <= 0) {
                button.disabled = true;
                button.setAttribute('aria-disabled', 'true');
            } else if (!defaultButton) {
                defaultButton = button;
            }
            this.sizeOptionsContainer.appendChild(button);
        });
        if (defaultButton) {
            this.activateSizeButton(defaultButton);
        } else {
            this.selectedSize = '';
            const note = document.createElement('div');
            note.className = 'text-muted small';
            note.textContent = 'No sizes available for this color';
            this.sizeOptionsContainer.appendChild(note);
            this.updateMaxQtyForSelection();
        }
    }

    buildVariantSizesFromData() {
        this.variantSizesByColor = {};
        this.variantColors = [];
        this.allVariants.forEach(variant => {
            const color = this.normalizeVariantString(variant.color_name);
            const size = this.normalizeVariantString(variant.size_name);
            if (!color || !size) return;
            if (!Object.prototype.hasOwnProperty.call(this.variantSizesByColor, color)) {
                this.variantSizesByColor[color] = {};
            }
            this.variantSizesByColor[color][size] = Math.max(0, Number.isFinite(variant.stock) ? variant.stock : 0);
            this.variantColors.push(color);
        });
        this.variantColors = Array.from(new Set(this.variantColors));
    }

    applyVariantOptions(data) {
        const colorsRaw = Array.isArray(data.color_options_detail) ? data.color_options_detail : [];
        const fallbackColors = this.variantColors.map(name => ({ value: name }));
        const colorDetails = colorsRaw.length ? colorsRaw : fallbackColors;
        if (colorDetails.length) {
            this.renderColorOptions(colorDetails);
        }
        if (this.selectedColor) {
            this.renderSizeOptionsForColor(this.selectedColor);
        }
    }

    normalizeVariantString(value) {
        if (value === undefined || value === null) return '';
        return String(value).trim();
    }

    getButtonColorName(button) {
        if (!button) return '';
        return this.normalizeVariantString(button.getAttribute('data-color-name') || button.dataset.colorName || button.textContent || '');
    }

    getButtonSizeName(button) {
        if (!button) return '';
        return this.normalizeVariantString(button.getAttribute('data-size') || button.dataset.size || button.textContent.split('(')[0]);
    }

    updateProductInfo() {
        // Update color label
        const colorLabel = document.querySelector('.option-label');
        const colorNames = {
            'navy': 'Navy',
            'gray': 'Gray',
            'brown': 'Brown',
            'cream': 'Cream',
            'navy-stripe': 'Navy Merino'
        };
        
        if (colorLabel && colorLabel.textContent.includes('Color:')) {
            colorLabel.textContent = `Color: ${colorNames[this.selectedColor] || 'Navy Merino'}`;
        }
    }

    // Quantity Controls
    setupQuantityControls() {
        const decreaseBtn = document.getElementById('decreaseQty');
        const increaseBtn = document.getElementById('increaseQty');
        const quantityInput = document.getElementById('quantity');

        decreaseBtn.addEventListener('click', () => {
            if (this.quantity > 1) {
                this.quantity--;
                quantityInput.value = this.quantity;
                this.animateQuantityChange();
            }
        });

        increaseBtn.addEventListener('click', () => {
            const cap = Number.isFinite(this.maxQty) && this.maxQty > 0 ? this.maxQty : 1;
            if (this.quantity < cap) {
                this.quantity++;
                quantityInput.value = this.quantity;
                this.animateQuantityChange();
            }
        });

        // Real-time validation while typing
        quantityInput.addEventListener('input', () => this.clampQuantityInput(quantityInput, true));
        quantityInput.addEventListener('change', () => this.clampQuantityInput(quantityInput));
        quantityInput.addEventListener('blur', () => this.clampQuantityInput(quantityInput));
        quantityInput.addEventListener('keydown', (event) => {
            if (event.key === 'Enter') {
                this.clampQuantityInput(quantityInput);
                event.preventDefault();
            }
        });
        quantityInput.min = '1';
        quantityInput.max = String(this.maxQty);
    }

    clampQuantityInput(input, isRealTime = false) {
        if (!input) return;
        const cap = Number.isFinite(this.maxQty) && this.maxQty > 0 ? this.maxQty : 1;
        let parsed = parseInt(input.value, 10);
        
        // For real-time validation, clamp immediately without waiting
        if (isRealTime) {
            if (Number.isNaN(parsed) || input.value === '') {
                // Allow empty or invalid during typing, will be fixed on blur
                return;
            }
            if (parsed > cap) {
                // Immediately clamp to max
                this.quantity = cap;
                input.value = String(cap);
                // Show notification only once per typing session
                if (!this.hasShownStockWarning) {
                    this.showErrorNotification(`Maximum available quantity is ${cap}`);
                    this.hasShownStockWarning = true;
                    // Reset flag after 2 seconds
                    setTimeout(() => { this.hasShownStockWarning = false; }, 2000);
                }
                return;
            }
            if (parsed < 1) {
                this.quantity = 1;
                input.value = '1';
                return;
            }
            this.quantity = parsed;
            return;
        }
        
        // For blur/change events, do full validation
        if (Number.isNaN(parsed)) parsed = 1;
        const clamped = Math.min(Math.max(parsed, 1), cap);
        
        // Show warning if user tried to exceed stock
        if (parsed > cap) {
            this.showErrorNotification(`Maximum available quantity is ${cap}. Quantity adjusted.`);
        }
        
        if (clamped !== this.quantity) {
            this.quantity = clamped;
            input.value = String(clamped);
            this.animateQuantityChange();
        } else {
            input.value = String(clamped);
        }
    }

    animateQuantityChange() {
        const quantityInput = document.getElementById('quantity');
        quantityInput.style.transform = 'scale(1.1)';
        quantityInput.style.background = '#f0f8ff';
        
        setTimeout(() => {
            quantityInput.style.transform = 'scale(1)';
            quantityInput.style.background = 'white';
        }, 200);
    }

    // Add to Cart Functionality
    setupAddToCart() {
        const addToCartBtn = document.getElementById('addToCartBtn');
        const cartNotification = document.getElementById('cartNotification');
        if (!addToCartBtn) return;
        addToCartBtn.addEventListener('click', () => {
            this.addToCart();
        });
    }

    async addToCart() {
        const addToCartBtn = document.getElementById('addToCartBtn');
        const cartNotification = document.getElementById('cartNotification');
        if (!addToCartBtn) return;

        // Show loading state
        addToCartBtn.classList.add('loading');
        addToCartBtn.disabled = true;
        const productId = addToCartBtn.getAttribute('data-product-id');
        const qtyInput = document.getElementById('quantity');
        const qty = qtyInput ? parseInt(qtyInput.value || '1', 10) : 1;

        const form = new URLSearchParams();
        form.set('product_id', String(productId || ''));
        form.set('qty', String(Number.isFinite(qty) && qty > 0 ? qty : 1));
        // Include selected color/size if present
        const selectedColorBtn = document.querySelector('.color-option.active');
        const selectedSizeBtn = document.querySelector('.size-option.active');
        const colorName = selectedColorBtn ? (selectedColorBtn.getAttribute('data-color-name') || selectedColorBtn.textContent.trim()) : '';
        const sizeName = selectedSizeBtn ? (selectedSizeBtn.getAttribute('data-size') || selectedSizeBtn.textContent.trim()) : '';
        if (colorName) form.set('color', colorName);
        if (sizeName) form.set('size', sizeName);

        try {
            const res = await fetch('/cart/add', {
                method: 'POST',
                headers: {
                    'Accept': 'application/json',
                    'Content-Type': 'application/x-www-form-urlencoded'
                },
                credentials: 'same-origin',
                cache: 'no-store',
                body: form.toString()
            });
            let data = null;
            try {
                const ct = res.headers.get('content-type') || '';
                if (ct.includes('application/json')) data = await res.json();
            } catch {}

            // UI Reset
            addToCartBtn.classList.remove('loading');
            addToCartBtn.disabled = false;

            // Check for errors
            if (data && !data.ok && data.error) {
                // Handle stock-related errors
                if (data.error === 'already_at_max_stock' || data.error === 'exceeds_stock') {
                    const errorMsg = data.message || 'Cannot add more items. Stock limit reached.';
                    this.showErrorNotification(errorMsg);
                    return;
                }
                // Handle other errors
                alert(data.message || 'Failed to add to cart. Please try again.');
                return;
            }

            // Success feedback
            this.showSuccessNotification('Added to cart!');
            addToCartBtn.style.background = '#f0f8f0';
            addToCartBtn.style.color = '#2d5a2d';
            addToCartBtn.style.border = '1px solid #2d5a2d';
            const txt = addToCartBtn.querySelector('.btn-text');
            if (txt) txt.textContent = 'Added!';
            setTimeout(() => {
                addToCartBtn.style.background = '#fff';
                addToCartBtn.style.color = '#111';
                addToCartBtn.style.border = '1px solid #111';
                if (txt) txt.textContent = 'Add to Cart';
            }, 1500);

            // Update cart count badge if present
            if (data && typeof data.cart_count === 'number') {
                const cartCountElement = document.querySelector('#cart-count');
                if (cartCountElement) {
                    cartCountElement.textContent = String(data.cart_count);
                    cartCountElement.style.display = data.cart_count > 0 ? 'block' : 'none';
                }
            }

            // Animate to cart
            this.animateAddToCart();
            try { localStorage.setItem('cart:update', String(Date.now())); } catch (_) {}
        } catch (e) {
            // Reset state on error
            addToCartBtn.classList.remove('loading');
            addToCartBtn.disabled = false;
            alert('Failed to add to cart. Please try again.');
        }
    }

    showSuccessNotification(message) {
        const existing = document.querySelector('.product-notification-popup');
        if (existing) existing.remove();
        const existingBackdrop = document.querySelector('.product-notification-backdrop');
        if (existingBackdrop) existingBackdrop.remove();
        
        const backdrop = document.createElement('div');
        backdrop.className = 'product-notification-backdrop';
        document.body.appendChild(backdrop);
        
        const popup = document.createElement('div');
        popup.className = 'product-notification-popup success';
        popup.innerHTML = `
          <span class="product-notification-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
              <polyline points="20 6 9 17 4 12"></polyline>
            </svg>
          </span>
          <div class="product-notification-message">${message}</div>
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
        }, 2000);
    }

    showErrorNotification(message) {
        const existing = document.querySelector('.product-notification-popup');
        if (existing) existing.remove();
        const existingBackdrop = document.querySelector('.product-notification-backdrop');
        if (existingBackdrop) existingBackdrop.remove();
        
        const backdrop = document.createElement('div');
        backdrop.className = 'product-notification-backdrop';
        document.body.appendChild(backdrop);
        
        const popup = document.createElement('div');
        popup.className = 'product-notification-popup error';
        popup.innerHTML = `
          <span class="product-notification-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
              <circle cx="12" cy="12" r="10"></circle>
              <line x1="12" y1="8" x2="12" y2="12"></line>
              <line x1="12" y1="16" x2="12.01" y2="16"></line>
            </svg>
          </span>
          <div class="product-notification-message">${message}</div>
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
        }, 2000);
    }

    animateAddToCart() {
        const mainImage = this.mainImage;
        const cartBtn = document.querySelector('.add-to-cart-btn');
        
        // Create flying image animation
        const flyingImage = mainImage.cloneNode(true);
        flyingImage.style.position = 'fixed';
        flyingImage.style.width = '60px';
        flyingImage.style.height = '60px';
        flyingImage.style.borderRadius = '8px';
        flyingImage.style.zIndex = '9999';
        flyingImage.style.pointerEvents = 'none';
        flyingImage.style.transition = 'all 0.8s cubic-bezier(0.25, 0.46, 0.45, 0.94)';
        
        const mainImageRect = mainImage.getBoundingClientRect();
        const cartBtnRect = cartBtn.getBoundingClientRect();
        
        flyingImage.style.left = mainImageRect.left + 'px';
        flyingImage.style.top = mainImageRect.top + 'px';
        
        document.body.appendChild(flyingImage);
        
        setTimeout(() => {
            flyingImage.style.left = cartBtnRect.left + cartBtnRect.width/2 - 30 + 'px';
            flyingImage.style.top = cartBtnRect.top + cartBtnRect.height/2 - 30 + 'px';
            flyingImage.style.transform = 'scale(0.5)';
            flyingImage.style.opacity = '0';
        }, 100);
        
        setTimeout(() => {
            document.body.removeChild(flyingImage);
        }, 900);
    }

    updateCartCount() {
        const cart = JSON.parse(localStorage.getItem('cart') || '[]');
        const totalItems = cart.reduce((sum, item) => sum + item.quantity, 0);
        
        // Update cart count in header if exists
        const cartCountElement = document.querySelector('.cart-count');
        if (cartCountElement) {
            cartCountElement.textContent = totalItems;
            cartCountElement.style.display = totalItems > 0 ? 'block' : 'none';
        }
    }

    // Wishlist Functionality
    setupWishlist() {
        const wishlistBtn = document.querySelector('.wishlist-btn');
        if (!wishlistBtn) return;
        const productId = wishlistBtn.getAttribute('data-product-id');
        let isWishlisted = wishlistBtn.getAttribute('data-initial-wishlisted') === '1';
        wishlistBtn.innerHTML = isWishlisted ? '❤️' : '♡';

        wishlistBtn.addEventListener('click', () => {
            if (!productId) return;
            const form = new URLSearchParams();
            form.set('product_id', String(productId));
            wishlistBtn.disabled = true;
            const prev = wishlistBtn.innerHTML;
            wishlistBtn.innerHTML = '…';

            fetch('/wishlist/toggle', {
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
                if (data && data.ok) {
                    isWishlisted = !!data.is_wishlisted;
                    wishlistBtn.innerHTML = isWishlisted ? '❤️' : '♡';
                    wishlistBtn.style.transform = 'scale(1.2)';
                    setTimeout(() => { wishlistBtn.style.transform = 'scale(1)'; }, 200);
                } else if (data && data.error === 'unauthorized') {
                    alert('Please log in as a buyer to use wishlist.');
                    wishlistBtn.innerHTML = prev;
                } else {
                    wishlistBtn.innerHTML = prev;
                }
            })
            .catch(() => {
                wishlistBtn.innerHTML = prev;
            })
            .finally(() => {
                wishlistBtn.disabled = false;
            });
        });
    }

    // Zoom functionality
    setupZoom() {
        // Zoom is handled by the modal/lightbox functionality
        // This method exists to prevent initialization errors
    }

    // Image hover effects
    setupImageHover() {
        // Hover effects are handled by CSS and the modal
        // This method exists to prevent initialization errors
    }

    // Utility Methods
    loadImagesFromDOM() {
        try {
            // CRITICAL: Get the main image src FIRST - this is what matches the home page
            const mainImgElement = document.getElementById('currentImage');
            const mainImageSrc = mainImgElement ? mainImgElement.src : null;
            
            const thumbs = Array.from(document.querySelectorAll('.thumbnail img'));
            const built = thumbs.map((img, index) => {
                // For the first image (index 0), ALWAYS use the main image src
                // This ensures it matches what's shown on the home page
                if (index === 0 && mainImageSrc) {
                    return { main: mainImageSrc, detail: mainImageSrc };
                }
                return { main: img.src, detail: img.src };
            });
            
            if (built.length > 0) {
                this.images = built;
                // Double-check: Force first image to match main image
                if (mainImageSrc && built[0]) {
                    built[0].main = mainImageSrc;
                    built[0].detail = mainImageSrc;
                    this.images[0] = { main: mainImageSrc, detail: mainImageSrc };
                }
            } else if (mainImageSrc) {
                // If no thumbnails but we have main image, use it
                this.images = [{ main: mainImageSrc, detail: mainImageSrc }];
            } else {
                // Fallback to placeholders if no DOM images found
                this.images = [
                    {
                        main: 'https://images.unsplash.com/photo-1620799140408-edc6dcb6d633?w=600&h=700&fit=crop',
                        detail: 'https://images.unsplash.com/photo-1620799139834-6b8f844fbe61?w=400&h=500&fit=crop'
                    }
                ];
            }
            
            // Ensure currentImageIndex is 0 (showing the primary image)
            this.currentImageIndex = 0;
        } catch (e) {
            console.error('Error loading images from DOM:', e);
            // In case of any error, keep a safe fallback
            this.images = [
                {
                    main: 'https://images.unsplash.com/photo-1620799140408-edc6dcb6d633?w=600&h=700&fit=crop',
                    detail: 'https://images.unsplash.com/photo-1620799139834-6b8f844fbe61?w=400&h=500&fit=crop'
                }
            ];
            this.currentImageIndex = 0;
        }
    }
    preloadImages() {
        this.images.forEach(imageSet => {
            const mainImg = new Image();
            const detailImg = new Image();
            mainImg.src = imageSet.main;
            detailImg.src = imageSet.detail;
        });
    }

    // ---------------- Reviews -----------------
    async loadProductReviews() {
        try {
            if (!this.productId) return;
            const res = await fetch(`/api/product/reviews?product_id=${encodeURIComponent(String(this.productId))}`, { cache: 'no-store', credentials: 'same-origin' });
            const data = await res.json();
            if (!res.ok || !data || data.error) return;
            const counts = data.counts || {1:0,2:0,3:0,4:0,5:0};
            this.reviewsCounts = counts;
            this.reviewsAverage = Number(data.average || 0);
            this.reviews = Array.isArray(data.items) ? data.items : [];
            this.reviewsPage = 1;
            this.renderRatingSummary();
            this.renderReviewsList();
            const loadMore = document.getElementById('pd-load-more');
            if (loadMore) {
                loadMore.onclick = () => {
                    this.reviewsPage += 1;
                    this.renderReviewsList();
                };
            }
        } catch {}
    }

    renderRatingSummary() {
        const el = document.getElementById('pd-rating-summary');
        if (!el) return;
        const avg = this.reviewsAverage || 0;
        const total = (this.reviews || []).length;
        const counts = this.reviewsCounts || {1:0,2:0,3:0,4:0,5:0};
        const bar = (n) => {
            const pct = total > 0 ? Math.round((counts[n] / total) * 100) : 0;
            return `
              <div class="rating-bar">
                <span class="rating-label">${n}★</span>
                <div class="bar"><div class="fill" style="width:${pct}%;height:8px;background:#ffc107"></div></div>
                <span class="count">${counts[n] || 0}</span>
              </div>
            `;
        };
        el.innerHTML = `
          <div class="overall-rating">
            <div class="rating-number">${avg.toFixed(1)}</div>
            <div class="rating-stars">
              <div class="stars">${this.renderStars(Math.round(avg))}</div>
              <div class="rating-text">${avg.toFixed(1)} out of 5</div>
            </div>
          </div>
          <div class="rating-breakdown">
            ${bar(5)}
            ${bar(4)}
            ${bar(3)}
            ${bar(2)}
            ${bar(1)}
          </div>
        `;
    }

    renderReviewsList() {
        const list = document.getElementById('pd-reviews-list');
        const loadMore = document.getElementById('pd-load-more');
        if (!list) return;
        const page = this.reviewsPage || 1;
        const size = this.reviewsPageSize || 6;
        const upto = page * size;
        const items = (this.reviews || []).slice(0, upto);
        list.innerHTML = items.map(it => {
                        const name = (it.buyer_name || 'Buyer').trim() || 'Buyer';
            const initial = name.substring(0,1).toUpperCase();
            const rating = Number(it.rating || 0);
            const comment = (it.comment || '').toString();
            const when = it.created_at ? new Date(it.created_at).toLocaleDateString() : '';
                        const productName = (it.product_name || '').trim();
                        const avatarUrl = (it.buyer_avatar_url || '').trim();
                        const buyerAddress = (it.buyer_address || '').trim();
                        const avatarMarkup = avatarUrl
                                ? `<img class="reviewer-avatar-img" src="${avatarUrl}" alt="${name} avatar">`
                                : `<div class="reviewer-avatar">${initial}</div>`;
                        const addressMarkup = buyerAddress ? `<div class="review-location">📍 ${buyerAddress}</div>` : '';
                        const productMarkup = productName ? `<div class="review-product">Reviewed product: ${productName}</div>` : '';
            return `
              <div class="review-item">
                <div class="review-header">
                  <div class="reviewer-info">
                                        ${avatarMarkup}
                    <div class="reviewer-details">
                      <div class="reviewer-name">${name}</div>
                      <div class="review-date">${when}</div>
                                            ${addressMarkup}
                    </div>
                  </div>
                  <div class="review-rating"><div class="stars">${this.renderStars(rating)}</div></div>
                </div>
                                ${productMarkup}
                <div class="review-content"><p>${comment}</p></div>
              </div>
            `;
        }).join('');
        if (loadMore) {
            loadMore.style.display = (this.reviews || []).length > items.length ? 'inline-block' : 'none';
        }
    }

    renderStars(n) {
        const r = Math.max(0, Math.min(5, Number(n||0)));
        return Array.from({length:5}, (_,i)=>`<span class="star ${i<r?'filled':''}">★</span>`).join('');
    }
}

// --- Lightbox/Modal for Main Image ---
function createImageModal() {
    // Create modal elements
    const modal = document.createElement('div');
    modal.id = 'imageModal';
    modal.style.position = 'fixed';
    modal.style.top = 0;
    modal.style.left = 0;
    modal.style.width = '100vw';
    modal.style.height = '100vh';
    modal.style.background = 'rgba(0,0,0,0.7)';
    modal.style.display = 'flex';
    modal.style.alignItems = 'center';
    modal.style.justifyContent = 'center';
    modal.style.zIndex = 2000;
    modal.style.opacity = 0;
    modal.style.transition = 'opacity 0.25s cubic-bezier(0.4,0,0.2,1)';

    const img = document.createElement('img');
    img.style.maxWidth = '90vw';
    img.style.maxHeight = '90vh';
    img.style.borderRadius = '16px';
    img.style.boxShadow = '0 8px 32px rgba(0,0,0,0.3)';
    img.style.transition = 'transform 0.3s cubic-bezier(0.25,0.46,0.45,0.94)';
    img.style.transform = 'scale(0.98)';

    modal.appendChild(img);
    document.body.appendChild(modal);
    setTimeout(() => { modal.style.opacity = 1; img.style.transform = 'scale(1)'; }, 10);

    // Close modal on click outside or ESC
    function closeModal() {
        modal.style.opacity = 0;
        setTimeout(() => { document.body.removeChild(modal); }, 250);
        document.removeEventListener('keydown', escListener);
    }
    modal.addEventListener('click', (e) => { if (e.target === modal) closeModal(); });
    function escListener(e) { if (e.key === 'Escape') closeModal(); }
    document.addEventListener('keydown', escListener);

    return img;
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    const productPage = new ProductDetailPage();
    
    // Preload images for smooth transitions
    productPage.preloadImages();

    // Lightbox: show modal when main image is clicked
    const mainImage = document.getElementById('currentImage');
    if (mainImage) {
        mainImage.style.cursor = 'zoom-in';
        mainImage.addEventListener('click', () => {
            const img = createImageModal();
            img.src = mainImage.src;
            img.alt = mainImage.alt || '';
        });
    }
    
    // Add smooth scroll behavior
    document.documentElement.style.scrollBehavior = 'smooth';
    
    // Add intersection observer for animations
    const observerOptions = {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    };
    
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.style.animation = 'slideInUp 0.6s ease forwards';
            }
        });
    }, observerOptions);
    
    // Observe elements for animation
    const animateElements = document.querySelectorAll('.product-info > *');
    animateElements.forEach(el => {
        el.style.opacity = '0';
        el.style.transform = 'translateY(30px)';
        observer.observe(el);
    });
    
    // Add keyboard navigation
    document.addEventListener('keydown', (e) => {
        if (e.key === 'ArrowLeft') {
            const prevIndex = productPage.currentImageIndex > 0 
                ? productPage.currentImageIndex - 1 
                : productPage.images.length - 1;
            productPage.switchToImage(prevIndex);
        } else if (e.key === 'ArrowRight') {
            const nextIndex = (productPage.currentImageIndex + 1) % productPage.images.length;
            productPage.switchToImage(nextIndex);
        }
    });
    
    // Add search functionality
    const searchInput = document.querySelector('.search-input');
    if (searchInput) {
        searchInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                const query = e.target.value.trim();
                if (query) {
                    console.log('Searching for:', query);
                    // Implement search functionality here
                }
            }
        });
    }
    
    // Performance optimization: Lazy load images
    if ('IntersectionObserver' in window) {
        const imageObserver = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    const img = entry.target;
                    img.src = img.dataset.src;
                    img.classList.remove('lazy');
                    imageObserver.unobserve(img);
                }
            });
        });
        
        document.querySelectorAll('img[data-src]').forEach(img => {
            imageObserver.observe(img);
        });
    }
});

// Export for potential module use
if (typeof module !== 'undefined' && module.exports) {
    module.exports = ProductDetailPage;
}
