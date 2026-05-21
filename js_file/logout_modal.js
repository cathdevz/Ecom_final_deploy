// Global Logout Confirmation Modal
(function() {
  function ensureModal() {
    let modal = document.getElementById('logoutConfirmModal');
    if (modal) return modal;

    modal = document.createElement('div');
    modal.id = 'logoutConfirmModal';
    modal.setAttribute('aria-hidden', 'true');
    modal.style.cssText = `
      position: fixed; inset: 0; display: none; align-items: center; justify-content: center;
      background: rgba(30,30,30,0.35); z-index: 2000; padding: 20px;
      backdrop-filter: blur(10px) saturate(180%);
      -webkit-backdrop-filter: blur(10px) saturate(180%);
    `;

    const dialog = document.createElement('div');
    dialog.style.cssText = `
      width: 100%; max-width: 420px;
      background: rgba(40,40,40,0.45);
      border-radius: 18px;
      box-shadow: 0 20px 60px rgba(0,0,0,0.25);
      overflow: hidden;
      font-family: inherit;
      backdrop-filter: blur(20px) saturate(180%);
      -webkit-backdrop-filter: blur(20px) saturate(180%);
      border: 1.5px solid rgba(255,255,255,0.18);
    `;

    const header = document.createElement('div');
    header.textContent = 'Confirm Logout';
    header.style.cssText = `
      padding: 16px 20px; font-size: 18px; font-weight: 600;
      background: rgba(30,30,30,0.7); color: #fff;
      border-bottom: 1px solid rgba(255,255,255,0.12);
    `;

    const body = document.createElement('div');
    body.innerHTML = '<p style="margin:0; color:#fff; font-size:14px; line-height:1.5;">Are you sure you want to log out?</p>';
    body.style.cssText = 'padding: 18px 20px; background: transparent;';

    const footer = document.createElement('div');
    footer.style.cssText = 'display:flex; gap:10px; justify-content:flex-end; padding: 14px 16px; background:transparent;';

    const cancelBtn = document.createElement('button');
    cancelBtn.textContent = 'Cancel';
    cancelBtn.style.cssText = `
      padding: 8px 14px; border-radius: 10px; border: 1px solid #e5e7eb; background: #fff; cursor: pointer;
      font-weight: 600; color: #111;
    `;

    const confirmBtn = document.createElement('button');
    confirmBtn.textContent = 'Log Out';
    confirmBtn.style.cssText = `
      padding: 8px 14px; border-radius: 10px; border: none; background: #dc2626; color: #fff; cursor: pointer;
      font-weight: 700;
    `;

    footer.appendChild(cancelBtn);
    footer.appendChild(confirmBtn);

    dialog.appendChild(header);
    dialog.appendChild(body);
    dialog.appendChild(footer);
    modal.appendChild(dialog);

    document.body.appendChild(modal);

    function open() {
      modal.style.display = 'flex';
      modal.setAttribute('aria-hidden', 'false');
    }
    function close() {
      modal.style.display = 'none';
      modal.setAttribute('aria-hidden', 'true');
    }

    // Close on overlay click
    modal.addEventListener('click', (e) => { if (e.target === modal) close(); });
    cancelBtn.addEventListener('click', close);

    return { modal, open, close, confirmBtn };
  }

  function attachHandlers() {
    const links = Array.from(document.querySelectorAll('a[data-logout="true"]'));
    if (!links.length) return;
    const modalCtl = ensureModal();

    links.forEach(link => {
      link.addEventListener('click', function(e) {
        // Allow keyboard open as well
        e.preventDefault();
        const targetHref = this.getAttribute('href');
        modalCtl.open();
        const onConfirm = () => {
          modalCtl.close();
          window.location.href = targetHref;
          modalCtl.confirmBtn.removeEventListener('click', onConfirm);
        };
        modalCtl.confirmBtn.addEventListener('click', onConfirm);
      });
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', attachHandlers);
  } else {
    attachHandlers();
  }
})();
