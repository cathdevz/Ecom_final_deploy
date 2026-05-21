// Styled Popup Utilities for Buyer Pages
// Replaces native alert() and confirm() with styled modals

// Styled Alert Modal
function showStyledAlert(message, title = 'Alert') {
  return new Promise((resolve) => {
    // Remove existing modals
    const existing = document.querySelector('.buyer-alert-modal');
    if (existing) existing.remove();
    const existingBackdrop = document.querySelector('.buyer-alert-backdrop');
    if (existingBackdrop) existingBackdrop.remove();

    // Create backdrop
    const backdrop = document.createElement('div');
    backdrop.className = 'buyer-alert-backdrop';
    document.body.appendChild(backdrop);

    // Create modal
    const modal = document.createElement('div');
    modal.className = 'buyer-alert-modal';
    modal.innerHTML = `
      <div class="buyer-alert-content">
        <div class="buyer-alert-header">
          <h2 class="buyer-alert-title">${title}</h2>
          <button class="buyer-alert-close" aria-label="Close">×</button>
        </div>
        <div class="buyer-alert-body">
          <p class="buyer-alert-message">${message}</p>
        </div>
        <div class="buyer-alert-footer">
          <button class="buyer-alert-ok">OK</button>
        </div>
      </div>
    `;
    document.body.appendChild(modal);

    const closeBtn = modal.querySelector('.buyer-alert-close');
    const okBtn = modal.querySelector('.buyer-alert-ok');

    const closeModal = () => {
      modal.classList.remove('show');
      backdrop.classList.remove('show');
      setTimeout(() => {
        modal.remove();
        backdrop.remove();
        resolve();
      }, 300);
    };

    closeBtn.addEventListener('click', closeModal);
    okBtn.addEventListener('click', closeModal);
    backdrop.addEventListener('click', closeModal);
    
    // Close when clicking outside modal content (on modal container itself)
    modal.addEventListener('click', (e) => {
      if (e.target === modal) {
        closeModal();
      }
    });

    // Show modal
    setTimeout(() => {
      modal.classList.add('show');
      backdrop.classList.add('show');
    }, 10);

    // Close on Escape key
    const handleEscape = (e) => {
      if (e.key === 'Escape') {
        closeModal();
        document.removeEventListener('keydown', handleEscape);
      }
    };
    document.addEventListener('keydown', handleEscape);
  });
}

// Styled Confirm Modal
function showStyledConfirm(message, title = 'Confirm', confirmText = 'Yes', cancelText = 'Cancel') {
  return new Promise((resolve) => {
    // Remove existing modals
    const existing = document.querySelector('.buyer-confirm-modal');
    if (existing) existing.remove();
    const existingBackdrop = document.querySelector('.buyer-confirm-backdrop');
    if (existingBackdrop) existingBackdrop.remove();

    // Create backdrop
    const backdrop = document.createElement('div');
    backdrop.className = 'buyer-confirm-backdrop';
    document.body.appendChild(backdrop);

    // Create modal
    const modal = document.createElement('div');
    modal.className = 'buyer-confirm-modal';
    modal.innerHTML = `
      <div class="buyer-confirm-content">
        <div class="buyer-confirm-header">
          <h2 class="buyer-confirm-title">${title}</h2>
          <button class="buyer-confirm-close" aria-label="Close">×</button>
        </div>
        <div class="buyer-confirm-body">
          <p class="buyer-confirm-message">${message}</p>
        </div>
        <div class="buyer-confirm-footer">
          <button class="buyer-confirm-cancel">${cancelText}</button>
          <button class="buyer-confirm-ok">${confirmText}</button>
        </div>
      </div>
    `;
    document.body.appendChild(modal);

    const closeBtn = modal.querySelector('.buyer-confirm-close');
    const cancelBtn = modal.querySelector('.buyer-confirm-cancel');
    const okBtn = modal.querySelector('.buyer-confirm-ok');

    const closeModal = (result) => {
      modal.classList.remove('show');
      backdrop.classList.remove('show');
      setTimeout(() => {
        modal.remove();
        backdrop.remove();
        resolve(result);
      }, 300);
    };

    closeBtn.addEventListener('click', () => closeModal(false));
    cancelBtn.addEventListener('click', () => closeModal(false));
    okBtn.addEventListener('click', () => closeModal(true));
    backdrop.addEventListener('click', () => closeModal(false));
    
    // Close when clicking outside modal content (on modal container itself)
    modal.addEventListener('click', (e) => {
      if (e.target === modal) {
        closeModal(false);
      }
    });

    // Show modal
    setTimeout(() => {
      modal.classList.add('show');
      backdrop.classList.add('show');
    }, 10);

    // Close on Escape key
    const handleEscape = (e) => {
      if (e.key === 'Escape') {
        closeModal(false);
        document.removeEventListener('keydown', handleEscape);
      }
    };
    document.addEventListener('keydown', handleEscape);
  });
}

// Replace native alert and confirm globally for buyer pages
if (typeof window !== 'undefined') {
  // Store original functions
  window._nativeAlert = window.alert;
  window._nativeConfirm = window.confirm;

  // Override alert
  window.alert = function(message) {
    return showStyledAlert(message, 'Alert');
  };

  // Override confirm
  window.confirm = function(message) {
    return showStyledConfirm(message, 'Confirm', 'OK', 'Cancel');
  };
}

