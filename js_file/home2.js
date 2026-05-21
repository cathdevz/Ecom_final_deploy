// Home 2 specific interactions: shuffle grid + force login redirects
(function() {
    document.addEventListener('DOMContentLoaded', function() {
      var cfg = (typeof window !== 'undefined' && window.home2Config) ? window.home2Config : {};
      var loginUrl = cfg && cfg.loginUrl ? cfg.loginUrl : '/login';
  
      if (cfg && cfg.shuffleEnabled) {
        shuffleGrid();
      }
  
      if (cfg && cfg.forceLoginRedirect) {
        enforceLoginRedirects();
        blockProductDetail();
      }
  
      function shuffleGrid() {
        var grid = document.querySelector('.grid');
        if (!grid) {
          return;
        }
        var cards = Array.from(grid.querySelectorAll('.card'));
        if (!cards.length) {
          return;
        }
        for (var i = cards.length - 1; i > 0; i--) {
          var j = Math.floor(Math.random() * (i + 1));
          var tmp = cards[i];
          cards[i] = cards[j];
          cards[j] = tmp;
        }
        cards.forEach(function(card) {
          grid.appendChild(card);
        });
      }
  
      function enforceLoginRedirects() {
        document.addEventListener('click', function(event) {
          var button = event.target.closest('button');
          if (!button) {
            return;
          }
          if (button.dataset.allowAction === 'true') {
            return;
          }
          event.preventDefault();
          event.stopImmediatePropagation();
          window.location.href = loginUrl;
        }, true);
  
        document.addEventListener('submit', function(event) {
          event.preventDefault();
          event.stopImmediatePropagation();
          window.location.href = loginUrl;
        }, true);
      }
  
      function blockProductDetail() {
        document.addEventListener('click', function(event) {
          var link = event.target.closest('.card .figure') || event.target.closest('.card .fx-title a');
          if (!link) {
            return;
          }
          // Allow links to product_detail2 (product2 route)
          var href = link.getAttribute('href') || '';
          if (href.includes('/product2/') || href.includes('product_detail2')) {
            return; // Allow navigation to product_detail2
          }
          // Block other product detail links
          event.preventDefault();
          event.stopImmediatePropagation();
          window.location.href = loginUrl;
        }, true);
      }
    });
  })();