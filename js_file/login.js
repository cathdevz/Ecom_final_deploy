document.addEventListener('DOMContentLoaded', function () {
  // Smooth navigate to signup with slide-out
  const signupLink = document.querySelector('.signup-link');
  if (signupLink) {
    signupLink.addEventListener('click', (e) => {
      e.preventDefault();
      const href = signupLink.getAttribute('href');
      document.body.classList.add('slide-out-to-left');
      setTimeout(() => { window.location.href = href; }, 400);
    });
  }

  // Eye toggle for password fields
  document.querySelectorAll('.toggle-password').forEach(btn => {
    btn.addEventListener('click', () => {
      const container = btn.parentElement;
      if (!container) return;
      const input = container.querySelector('input[type="password"], input[type="text"]');
      if (!input) return;
      const icon = btn.querySelector('i');
      if (!icon) return;
      
      const showing = input.type === 'text';
      input.type = showing ? 'password' : 'text';
      btn.setAttribute('aria-label', showing ? 'Show password' : 'Hide password');
      btn.setAttribute('aria-pressed', (!showing).toString());
      
      // Toggle between bi-eye and bi-eye-slash icons
      if (showing) {
        icon.classList.remove('bi-eye-slash');
        icon.classList.add('bi-eye');
        btn.style.color = '#000000';
      } else {
        icon.classList.remove('bi-eye');
        icon.classList.add('bi-eye-slash');
        btn.style.color = '#000000';
      }
    });
  });

  // Legacy role-tab support (if present)
  const roleTabs = document.querySelectorAll('#login-role-tabs .role-tab');
  const hiddenRole = document.getElementById('loginRole');
  if (roleTabs.length && hiddenRole) {
    roleTabs.forEach(tab => {
      tab.addEventListener('click', function () {
        const role = this.dataset.role || 'buyer';
        hiddenRole.value = role;
        roleTabs.forEach(t => t.classList.remove('active'));
        this.classList.add('active');
      });
    });
  }

  // New login tabs (Buyer/Seller/Rider)
  const loginTabs = document.querySelectorAll('.login-tabs .tab');
  const panes = document.querySelectorAll('.login-pane');
  if (loginTabs.length && panes.length) {
    loginTabs.forEach(tab => {
      tab.addEventListener('click', () => {
        const id = tab.dataset.tab;
        // activate tab
        loginTabs.forEach(t => t.classList.remove('is-active'));
        tab.classList.add('is-active');
        // show pane
        panes.forEach(p => p.classList.remove('is-active'));
        const pane = document.getElementById(id);
        if (pane) pane.classList.add('is-active');
      });
    });
  }

  // Lightweight validation per login form
  document.querySelectorAll('.login-form').forEach(form => {
    form.addEventListener('submit', e => {
      const inputs = form.querySelectorAll('.form-input[required]');
      let okay = true;
      inputs.forEach(inp => {
        if (!inp.value.trim()) {
          okay = false;
          inp.style.borderColor = '#e53e3e';
          inp.style.boxShadow = '0 0 0 3px rgba(229, 62, 62, 0.1)';
        } else {
          inp.style.borderColor = '';
          inp.style.boxShadow = '';
        }
      });
      if (!okay) {
        e.preventDefault();
        form.style.animation = 'shake 0.5s ease-in-out';
        setTimeout(() => (form.style.animation = ''), 500);
      }
    });
  });

  // Subtle focus elevation
  document.querySelectorAll('.form-input').forEach(input => {
    input.addEventListener('focus', function() {
      const parent = this.closest('.field') || this.parentElement;
      if (parent) parent.style.transform = 'translateY(-1px)';
    });
    input.addEventListener('blur', function() {
      const parent = this.closest('.field') || this.parentElement;
      if (parent) parent.style.transform = 'translateY(0)';
    });
  });
});

// Add shake animation keyframes once
(() => {
  const style = document.createElement('style');
  style.textContent = `
    @keyframes shake { 0%,100%{transform:translateX(0)} 25%{transform:translateX(-5px)} 75%{transform:translateX(5px)} }
  `;
  document.head.appendChild(style);
})();
