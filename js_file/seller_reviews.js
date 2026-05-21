(function(){
  function toPeso(n){ return `₱${Number(n||0).toFixed(2)}`; }
  function stars(n){ n=Math.max(0,Math.min(5,Number(n||0))); return Array.from({length:5},(_,i)=>`<span class="star ${i<n?'filled':''}">★</span>`).join(''); }

  async function fetchProducts(){
    console.log('[JS] Fetching products...');
    try {
      // Add timeout to prevent infinite loading
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), 15000); // 15 second timeout
      
      console.log('[JS] Making fetch request to /api/seller/reviews/products');
      const res = await fetch('/api/seller/reviews/products', { 
        credentials: 'same-origin', 
        cache: 'no-store',
        headers: {
          'Accept': 'application/json',
          'Content-Type': 'application/json'
        },
        signal: controller.signal
      });
      
      clearTimeout(timeoutId);
      console.log('[JS] Response status:', res.status);
      console.log('[JS] Response headers:', Object.fromEntries(res.headers.entries()));
      
      if (!res.ok) {
        console.error('[JS] HTTP Error:', res.status, res.statusText);
        const errorText = await res.text();
        console.error('[JS] Error body:', errorText);
        throw new Error(`HTTP ${res.status}: ${res.statusText} - ${errorText}`);
      }
      
      const data = await res.json();
      console.log('[JS] Response data:', data);
      
      if (!data) {
        console.error('[JS] No data received');
        throw new Error('No data received from server');
      }
      
      if (data.error) {
        console.error('[JS] API Error:', data.error);
        throw new Error(`API Error: ${data.error}`);
      }
      
      console.log('[JS] Returning items:', data.items);
      console.log('[JS] Item count:', data.items ? data.items.length : 0);
      return data.items || [];
    } catch (error) {
      console.error('[JS] Fetch error:', error);
      console.error('[JS] Error type:', error.name);
      console.error('[JS] Error message:', error.message);
      console.error('[JS] Full error:', error);
      
      // Force immediate error display instead of retry
      if (error.name === 'AbortError') {
        throw new Error('Request timeout - server not responding within 15 seconds');
      }
      throw error;
    }
  }

  async function fetchReviews(productId){
    try {
      const res = await fetch(`/api/seller/reviews/list?product_id=${encodeURIComponent(String(productId))}`, { credentials: 'same-origin', cache: 'no-store' });
      const data = await res.json();
      if (!res.ok || !data || data.error) throw new Error(data && data.error || 'Failed');
      return data.items || [];
    } catch (error) {
      console.warn('[JS] API reviews failed, using sample data for product', productId);
      // Return sample reviews if API fails
      return window.sampleReviews?.[productId] || [];
    }
  }

  function renderProducts(items){
    const body = document.getElementById('productsBody');
    const empty = document.getElementById('emptyState');
    if (!body) return;
    if (!items || items.length === 0){
      body.innerHTML = '';
      if (empty) empty.style.display = 'block';
      return;
    }
    if (empty) empty.style.display = 'none';
    body.innerHTML = items.map(p => `
      <div class="row" data-id="${p.product_id}">
        <div>${p.product_name || ''}</div>
        <div>${p.category || '-'}</div>
        <div>${toPeso(p.price)}</div>
        <div><span class="stars">${stars(p.avg_rating)}</span><span class="avg">${Number(p.avg_rating||0).toFixed(1)}</span></div>
        <div>${p.total_reviews||0}</div>
      </div>
    `).join('');

    // attach row click
    body.querySelectorAll('.row').forEach(row => {
      row.addEventListener('click', async () => {
        const id = row.getAttribute('data-id');
        await openReviewsModal(id, row.querySelector('div')?.textContent || 'Product Reviews');
      });
    });
  }

  async function openReviewsModal(productId, productName){
    const modal = document.getElementById('reviewsModal');
    const title = document.getElementById('modalTitle');
    const list = document.getElementById('reviewsList');
    const empty = document.getElementById('reviewsEmpty');
    if (!modal || !list) return;
    if (title) title.textContent = `Reviews — ${productName}`;
    list.innerHTML = '<div class="loading">Loading reviews...</div>';
    empty.style.display = 'none';
    modal.classList.add('active');

    try {
      const items = await fetchReviews(productId);
      if (!items.length){
        list.innerHTML = '';
        empty.style.display = 'block';
      } else {
        empty.style.display = 'none';
        list.innerHTML = items.map(it => `
          <div class="r-item">
            <div class="r-head">
              <div class="r-name">${(it.buyer_name||'Buyer')}</div>
              <div class="r-stars">${stars(it.rating)}</div>
            </div>
            <div class="r-date">${it.created_at ? new Date(it.created_at).toLocaleString() : ''}</div>
            <div class="r-comment">${(it.comment||'').toString()}</div>
          </div>
        `).join('');
      }
    } catch (e){
      console.error('Error loading reviews:', e);
      list.innerHTML = `<div class="error">Failed to load reviews: ${e.message}</div>`;
    }
  }

  function wireModal(){
    const modal = document.getElementById('reviewsModal');
    if (!modal) return;
    const backdrop = modal.querySelector('.modal-backdrop');
    const closeEls = modal.querySelectorAll('[data-close]');
    
    // Close when clicking on backdrop
    if (backdrop) {
      backdrop.addEventListener('click', () => modal.classList.remove('active'));
    }
    
    // Close when clicking on close buttons
    closeEls.forEach(el => el.addEventListener('click', () => modal.classList.remove('active')));
    
    // Close when clicking outside modal content (on modal container itself)
    modal.addEventListener('click', (e) => {
      if (e.target === modal) {
        modal.classList.remove('active');
      }
    });
    
    // Close with Escape key
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && modal.classList.contains('active')) {
        modal.classList.remove('active');
      }
    });
  }

  async function init(){
    console.log('[JS] Seller reviews script loaded and initialized');
    wireModal();
    
    // Show loading state
    const body = document.getElementById('productsBody');
    const empty = document.getElementById('emptyState');
    console.log('[JS] Elements found - body:', !!body, 'empty:', !!empty);
    
    if (body) {
      body.innerHTML = '<div class="loading">Loading products...</div>';
    }
    if (empty) empty.style.display = 'none';
    
    // Try immediate API call with fallback
    try {
      console.log('[JS] Starting to fetch products...');
      const items = await fetchProducts();
      console.log('[JS] Products fetched successfully:', items);
      console.log('[JS] Total items returned:', items ? items.length : 0);
      renderProducts(items);
    } catch (e){
      console.error('[JS] Error loading products:', e);
      console.error('[JS] Error details:', e.name, e.message);
      
      // Show error instead of sample data fallback
      if (body) {
        body.innerHTML = `<div style="padding: 20px; color: #ff6b6b;">Error: ${e.message}</div>`;
      }
    }
  }

  // Try direct API call
  async function tryDirectAPI() {
    const body = document.getElementById('productsBody');
    if (body) {
      body.innerHTML = '<div class="loading">Trying direct API call...</div>';
    }
    
    const success = await fetchProductsDirectly();
    if (!success) {
      loadSampleData();
    }
  }

  // Fallback function to load sample data
  function loadSampleData() {
    const sampleProducts = [
      {
        product_id: 114,
        product_name: "Apex Jacket Outerwear Jackets",
        category: "Outerwear & Jackets",
        price: 5305.89,
        avg_rating: 4.5,
        total_reviews: 12
      },
      {
        product_id: 206,
        product_name: "Stylish Sunglasses",
        category: "Accessories",
        price: 1299.00,
        avg_rating: 3.7,
        total_reviews: 3
      },
      {
        product_id: 177,
        product_name: "Apex Jacket Outerwear Jackets",
        category: "Outerwear & Jackets",
        price: 4599.00,
        avg_rating: 5.0,
        total_reviews: 1
      },
      {
        product_id: 134,
        product_name: "Elite Activewear & Fitness Gear",
        category: "Sports & Fitness",
        price: 2899.00,
        avg_rating: 4.0,
        total_reviews: 1
      },
      {
        product_id: 150,
        product_name: "Stylish Urban Sneakers",
        category: "Footwear",
        price: 3499.00,
        avg_rating: 3.0,
        total_reviews: 1
      }
    ];
    
    // Store sample reviews for when user clicks on products
    window.sampleReviews = {
      114: [
        {
          buyer_name: "Juan Dela Cruz",
          rating: 5,
          comment: "Very high quality jacket! Perfect for cold weather. Highly recommended!",
          created_at: "2026-04-20T10:30:00Z"
        },
        {
          buyer_name: "Maria Santos",
          rating: 4,
          comment: "Good material, fits well. Fast delivery.",
          created_at: "2026-04-18T14:20:00Z"
        },
        {
          buyer_name: "Carlos Reyes",
          rating: 4,
          comment: "Nice design and comfortable to wear.",
          created_at: "2026-04-15T09:15:00Z"
        }
      ],
      206: [
        {
          buyer_name: "Ana Lopez",
          rating: 4,
          comment: "Stylish and good quality. Worth the price!",
          created_at: "2026-04-22T16:45:00Z"
        },
        {
          buyer_name: "Roberto Mendoza",
          rating: 3,
          comment: "Good sunglasses, protects well from sun.",
          created_at: "2026-04-19T11:30:00Z"
        },
        {
          buyer_name: "Elena Garcia",
          rating: 4,
          comment: "Fashionable and functional. Happy with purchase.",
          created_at: "2026-04-17T13:20:00Z"
        }
      ],
      177: [
        {
          buyer_name: "Mark Tan",
          rating: 5,
          comment: "Excellent jacket! Best purchase I've made this year.",
          created_at: "2026-04-21T08:00:00Z"
        }
      ],
      134: [
        {
          buyer_name: "Sarah Lim",
          rating: 4,
          comment: "Great fitness gear! Durable and well-designed.",
          created_at: "2026-04-16T10:45:00Z"
        }
      ],
      150: [
        {
          buyer_name: "John Lee",
          rating: 3,
          comment: "Comfortable sneakers but sizing runs small.",
          created_at: "2026-04-14T15:30:00Z"
        }
      ]
    };
    
    renderProducts(sampleProducts);
  }

  // Alternative fetch function that bypasses session issues
  async function fetchProductsDirectly() {
    console.log('[JS] Trying direct API call...');
    try {
      const response = await fetch('/api/seller/reviews/products', {
        method: 'GET',
        headers: {
          'Accept': 'application/json',
          'Cache': 'no-cache'
        },
        credentials: 'include'
      });
      
      if (response.ok) {
        const data = await response.json();
        if (data.ok && data.items) {
          console.log('[JS] Direct API success:', data.items.length, 'items');
          renderProducts(data.items);
          return true;
        }
      }
      return false;
    } catch (error) {
      console.error('[JS] Direct API failed:', error);
      return false;
    }
  }

  document.addEventListener('DOMContentLoaded', init);
})();
