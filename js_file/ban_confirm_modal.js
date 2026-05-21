// Global Ban Confirmation Modal - Matches Logout Modal Design
(function() {
  console.log('ban_confirm_modal.js loaded');
  let modalController = null;
  
  function ensureModal() {
    if (modalController) return modalController;
    
    let modal = document.getElementById('banConfirmModal');
    if (modal) {
      // Modal exists but controller doesn't, create controller
      const body = modal.querySelector('#banConfirmBody');
      const confirmBtn = modal.querySelector('button:last-child');
      const cancelBtn = modal.querySelector('button:first-child');
      
      function openModal(message) {
        if (message && body) {
          const bodyP = body.querySelector('p');
          if (bodyP) {
            bodyP.textContent = message;
          }
        }
        modal.style.display = 'flex';
        modal.setAttribute('aria-hidden', 'false');
      }
      function closeModal() {
        modal.style.display = 'none';
        modal.setAttribute('aria-hidden', 'true');
      }
      
      modalController = { modal, open: openModal, close: closeModal, confirmBtn, cancelBtn, body };
      return modalController;
    }

    modal = document.createElement('div');
    modal.id = 'banConfirmModal';
    modal.setAttribute('aria-hidden', 'true');
    modal.style.cssText = `
      position: fixed !important; 
      inset: 0 !important; 
      display: none !important; 
      align-items: center !important; 
      justify-content: center !important;
      background: rgba(0,0,0,0.65) !important; 
      backdrop-filter: blur(4px) !important;
      z-index: 9999 !important; 
      padding: 20px !important;
    `;

    const dialog = document.createElement('div');
    dialog.style.cssText = `
      width: 100%; max-width: 420px; 
      background: linear-gradient(180deg, rgba(6,8,10,0.86), rgba(8,10,12,0.75)) !important;
      backdrop-filter: blur(20px) saturate(140%) !important;
      border: 1px solid rgba(255,255,255,0.04) !important;
      border-radius: 16px;
      box-shadow: 0 60px 180px rgba(1,6,15,0.8) !important;
      overflow: hidden; 
      font-family: inherit;
    `;

    const header = document.createElement('div');
    header.textContent = 'Confirm Ban';
    header.style.cssText = `
      padding: 16px 20px; font-size: 18px; font-weight: 600; 
      background: linear-gradient(180deg, #000000 0%, #111111 100%); 
      color: #fff;
    `;

    const body = document.createElement('div');
    body.id = 'banConfirmBody';
    body.innerHTML = '<p style="margin:0; color:#e6eef8; font-size:14px; line-height:1.5;">Are you sure you want to ban this account? This action will save the account to the ban database.</p>';
    body.style.cssText = 'padding: 18px 20px; background: linear-gradient(180deg, rgba(6,8,10,0.72), rgba(8,10,12,0.6)) !important;';

    const footer = document.createElement('div');
    footer.style.cssText = 'display:flex; gap:10px; justify-content:flex-end; padding: 14px 16px; background: linear-gradient(180deg, rgba(6,8,10,0.72), rgba(8,10,12,0.6)) !important;';

    const cancelBtn = document.createElement('button');
    cancelBtn.textContent = 'Cancel';
    cancelBtn.style.cssText = `
      padding: 8px 14px; border-radius: 10px; 
      border: 1px solid rgba(255,255,255,0.08) !important; 
      background: linear-gradient(180deg, rgba(255,255,255,0.02), rgba(255,255,255,0.008)) !important; 
      cursor: pointer;
      font-weight: 600; color: #e6eef8 !important; 
      transition: all 0.2s ease;
    `;
    cancelBtn.addEventListener('mouseenter', () => {
      cancelBtn.style.background = 'linear-gradient(180deg, rgba(255,255,255,0.04), rgba(255,255,255,0.02)) !important';
    });
    cancelBtn.addEventListener('mouseleave', () => {
      cancelBtn.style.background = 'linear-gradient(180deg, rgba(255,255,255,0.02), rgba(255,255,255,0.008)) !important';
    });

    const confirmBtn = document.createElement('button');
    confirmBtn.textContent = 'Ban';
    confirmBtn.style.cssText = `
      padding: 8px 14px; border-radius: 10px; 
      border: none; 
      background: linear-gradient(135deg, #dc2626 0%, #b91c1c 100%) !important; 
      color: #fff !important; 
      cursor: pointer;
      font-weight: 700; 
      transition: all 0.2s ease;
    `;
    confirmBtn.addEventListener('mouseenter', () => {
      confirmBtn.style.background = 'linear-gradient(135deg, #b91c1c 0%, #991b1b 100%) !important';
    });
    confirmBtn.addEventListener('mouseleave', () => {
      confirmBtn.style.background = 'linear-gradient(135deg, #dc2626 0%, #b91c1c 100%) !important';
    });

    footer.appendChild(cancelBtn);
    footer.appendChild(confirmBtn);

    dialog.appendChild(header);
    dialog.appendChild(body);
    dialog.appendChild(footer);
    modal.appendChild(dialog);

    document.body.appendChild(modal);

    function openModal(message) {
      console.log('openModal called with message:', message);
      console.log('Modal element:', modal);
      console.log('Current modal display:', modal.style.display);
      
      if (message) {
        const bodyP = body.querySelector('p');
        if (bodyP) {
          bodyP.textContent = message;
        }
      }
      
      console.log('Setting modal display to flex');
      modal.style.setProperty('display', 'flex', 'important');
      modal.setAttribute('aria-hidden', 'false');
      
      console.log('Modal display after setting:', modal.style.display);
      const computedStyle = window.getComputedStyle(modal);
      console.log('Modal computed style display:', computedStyle.display);
      console.log('Modal computed style z-index:', computedStyle.zIndex);
    }
    function closeModal() {
      modal.style.display = 'none';
      modal.setAttribute('aria-hidden', 'true');
    }

    // Close on overlay click
    modal.addEventListener('click', (e) => { 
      if (e.target === modal) {
        closeModal();
      }
    });
    
    // Cancel button click handler
    cancelBtn.addEventListener('click', closeModal);

    modalController = { modal, open: openModal, close: closeModal, confirmBtn, cancelBtn, body };
    return modalController;
  }

  // Global function to show ban confirmation
  window.showBanConfirm = function(message, onConfirm) {
    console.log('showBanConfirm called with message:', message);
    
    try {
      const modalCtl = ensureModal();
      console.log('Modal controller:', modalCtl);
      
      if (!modalCtl) {
        console.error('Failed to get modal controller');
        return;
      }
      
      // Update message if provided
      if (message) {
        const bodyP = modalCtl.modal.querySelector('#banConfirmBody p');
        if (bodyP) {
          bodyP.textContent = message;
        } else {
          console.warn('Could not find banConfirmBody p element');
        }
      }
      
      // Open modal
      console.log('Opening modal...');
      modalCtl.open(message);
      
      // Remove any existing event listeners by cloning the button
      // Find the footer (last div in dialog) and get the confirm button (last button in footer)
      const dialog = modalCtl.modal.querySelector('div:first-child');
      const footer = dialog ? dialog.querySelector('div:last-child') : null;
      const confirmBtn = footer ? footer.querySelector('button:last-child') : null;
      
      console.log('Dialog found:', !!dialog, 'Footer found:', !!footer, 'Confirm button found:', !!confirmBtn);
      
      if (confirmBtn && confirmBtn.parentNode) {
        const newConfirmBtn = confirmBtn.cloneNode(true);
        confirmBtn.parentNode.replaceChild(newConfirmBtn, confirmBtn);
        
        // Update modal controller reference
        modalCtl.confirmBtn = newConfirmBtn;
        
        // Add new click listener
        newConfirmBtn.addEventListener('click', () => {
          console.log('Confirm button clicked');
          modalCtl.close();
          if (onConfirm) {
            onConfirm();
          }
        });
        
        console.log('Confirm button event listener added');
      } else {
        console.error('Could not find confirm button. Dialog:', !!dialog, 'Footer:', !!footer);
        // Fallback: try to find by text content
        const allButtons = modalCtl.modal.querySelectorAll('button');
        console.log('All buttons found:', allButtons.length);
        allButtons.forEach((btn, idx) => {
          console.log(`Button ${idx}:`, btn.textContent);
        });
      }
    } catch (error) {
      console.error('Error in showBanConfirm:', error);
    }
  };

  // Replace native confirm for ban operations
  if (typeof window.originalConfirm === 'undefined') {
    window.originalConfirm = window.confirm;
  }
})();

