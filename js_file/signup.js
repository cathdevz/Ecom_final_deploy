// Load-in visual state
document.addEventListener('DOMContentLoaded', () => {
  document.body.classList.add('is-loaded');

  // Smooth navigate to login with slide-out
  const loginLink = document.querySelector('.login-link');
  if (loginLink) {
    loginLink.addEventListener('click', (e) => {
      e.preventDefault();
      const href = loginLink.getAttribute('href');
      document.body.classList.add('slide-out-to-right');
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
});

// Tab switching
const tabs = document.querySelectorAll(".tab");
const panes = document.querySelectorAll(".tab-content");
tabs.forEach(tab => {
  tab.addEventListener("click", () => {
    tabs.forEach(t => t.classList.remove("is-active"));
    panes.forEach(p => p.classList.remove("is-active"));
    tab.classList.add("is-active");
    document.getElementById(tab.dataset.tab).classList.add("is-active");
  });
});

// Custom Alert Function - White and Black Theme
function showCustomAlert(message) {
  // Remove existing alert if any
  const existing = document.querySelector('.custom-alert-overlay');
  if (existing) {
    existing.remove();
  }

  // Create overlay
  const overlay = document.createElement('div');
  overlay.className = 'custom-alert-overlay';
  
  // Create dialog
  const dialog = document.createElement('div');
  dialog.className = 'custom-alert-dialog';
  
  // Create body (no header)
  const body = document.createElement('div');
  body.className = 'custom-alert-body';
  body.textContent = message;
  body.style.paddingTop = '24px';
  
  // Create footer
  const footer = document.createElement('div');
  footer.className = 'custom-alert-footer';
  
  // Create OK button
  const okBtn = document.createElement('button');
  okBtn.className = 'custom-alert-btn';
  okBtn.textContent = 'OK';
  okBtn.addEventListener('click', () => {
    overlay.classList.remove('show');
    setTimeout(() => overlay.remove(), 300);
  });
  
  // Assemble dialog
  footer.appendChild(okBtn);
  dialog.appendChild(body);
  dialog.appendChild(footer);
  overlay.appendChild(dialog);
  
  // Add to body and show
  document.body.appendChild(overlay);
  setTimeout(() => overlay.classList.add('show'), 10);
  
  // Close on overlay click
  overlay.addEventListener('click', (e) => {
    if (e.target === overlay) {
      overlay.classList.remove('show');
      setTimeout(() => overlay.remove(), 300);
    }
  });
  
  // Close on Escape key
  const handleEscape = (e) => {
    if (e.key === 'Escape') {
      overlay.classList.remove('show');
      setTimeout(() => overlay.remove(), 300);
      document.removeEventListener('keydown', handleEscape);
    }
  };
  document.addEventListener('keydown', handleEscape);
}

// Password validation function
function validatePassword(password) {
  // At least 8 characters
  if (password.length < 8) {
    return { valid: false, message: "Password must be at least 8 characters long." };
  }
  
  // Check if contains at least one letter
  const hasLetter = /[a-zA-Z]/.test(password);
  if (!hasLetter) {
    return { valid: false, message: "Password must contain at least one letter." };
  }
  
  // Check if contains at least one number
  const hasNumber = /[0-9]/.test(password);
  if (!hasNumber) {
    return { valid: false, message: "Password must contain at least one number." };
  }
  
  return { valid: true, message: "" };
}

// Password validation with real-time feedback
document.querySelectorAll(".signup-form").forEach(form => {
  const passwordInput = form.querySelector('input[name="password"]');
  const confirmInput = form.querySelector('input[name="confirm_password"]');
  const requirements = form.querySelector('.password-requirements');
  
  // Real-time password validation
  if (passwordInput) {
    passwordInput.addEventListener('input', function() {
      const validation = validatePassword(this.value);
      if (requirements) {
        if (this.value.length > 0) {
          if (validation.valid) {
            requirements.style.color = 'rgba(76, 175, 80, 0.9)';
            requirements.textContent = '✓ Password meets requirements';
          } else {
            requirements.style.color = 'rgba(244, 67, 54, 0.9)';
            requirements.textContent = validation.message;
          }
        } else {
          requirements.style.color = 'rgba(255, 255, 255, 0.6)';
          requirements.textContent = 'Must be at least 8 characters with letters and numbers';
        }
      }
    });
  }
  
  // Form submission validation
  form.addEventListener("submit", e => {
    const password = passwordInput.value;
    const confirm = confirmInput.value;
    const emailInput = form.querySelector('input[name="email"]');
    const email = emailInput ? emailInput.value.trim() : '';
    const plateNumberInput = form.querySelector('input[name="plate_number"]');
    const plateNumber = plateNumberInput ? plateNumberInput.value.trim() : '';
    
    // Validate email is Gmail
    if (email && !email.toLowerCase().endsWith('@gmail.com')) {
      e.preventDefault();
      showCustomAlert("Please enter a valid Gmail address (e.g., example@gmail.com)");
      if (emailInput) emailInput.focus();
      return false;
    }
    
    // Validate plate number (6 or 7 characters) - for rider form only
    if (plateNumberInput && plateNumber) {
      if (plateNumber.length < 6 || plateNumber.length > 7) {
        e.preventDefault();
        showCustomAlert("Plate number must be 6 or 7 characters.");
        plateNumberInput.focus();
        return false;
      }
    }
    
    // Validate password strength
    const passwordValidation = validatePassword(password);
    if (!passwordValidation.valid) {
      e.preventDefault();
      showCustomAlert(passwordValidation.message);
      passwordInput.focus();
      return false;
    }
    
    // Validate password match
    if (password !== confirm) {
      e.preventDefault();
      showCustomAlert("Passwords do not match!");
      confirmInput.focus();
      return false;
    }
  });
});

// File upload filename display for seller and rider forms
function handleUserTypeChange(el) {
  const checkboxes = document.querySelectorAll('input[name="user_type"]');
  
  // Limit selection to 3 checkboxes
  let checkedCount = 0;
  checkboxes.forEach(checkbox => {
    if (checkbox.checked) {
      checkedCount++;
    }
  });
  
  if (checkedCount > 3) {
    el.checked = false;
    // Use styled toast notification instead of alert
    if (typeof showToast === 'function') {
      showToast('You can select up to 3 user types only.', 'warning', 'Selection Limit');
    } else {
      alert('You can select up to 3 user types only.');
    }
    return;
  }
}

document.addEventListener('DOMContentLoaded', function() {
  // Valid ID filename display
  const validIdInput = document.getElementById('valid_id');
  const validIdFilename = document.getElementById('valid_id_filename');
  
  if (validIdInput && validIdFilename) {
    validIdInput.addEventListener('change', function(e) {
      const file = e.target.files[0];
      if (file) {
        validIdFilename.textContent = file.name;
        validIdFilename.style.display = 'block';
      } else {
        validIdFilename.style.display = 'none';
      }
    });
  }
  
  // Business Permit filename display
  const businessPermitInput = document.getElementById('business_permit');
  const businessPermitFilename = document.getElementById('business_permit_filename');
  
  if (businessPermitInput && businessPermitFilename) {
    businessPermitInput.addEventListener('change', function(e) {
      const file = e.target.files[0];
      if (file) {
        businessPermitFilename.textContent = file.name;
        businessPermitFilename.style.display = 'block';
      } else {
        businessPermitFilename.style.display = 'none';
      }
    });
  }
  
  // Driver's License filename display
  const driversLicenseInput = document.getElementById('drivers_license_image');
  const driversLicenseFilename = document.getElementById('drivers_license_filename');
  
  if (driversLicenseInput && driversLicenseFilename) {
    driversLicenseInput.addEventListener('change', function(e) {
      const file = e.target.files[0];
      if (file) {
        driversLicenseFilename.textContent = file.name;
        driversLicenseFilename.style.display = 'block';
      } else {
        driversLicenseFilename.style.display = 'none';
      }
    });
  }
  
  // ORCR filename display
  const orcrInput = document.getElementById('orcr_image');
  const orcrFilename = document.getElementById('orcr_filename');
  
  if (orcrInput && orcrFilename) {
    orcrInput.addEventListener('change', function(e) {
      const file = e.target.files[0];
      if (file) {
        orcrFilename.textContent = file.name;
        orcrFilename.style.display = 'block';
      } else {
        orcrFilename.style.display = 'none';
      }
    });
  }
});

// PH Address dropdowns ONLY for Buyer
const buyerForm = document.querySelector('#buyer .signup-form');
if(buyerForm){
  const regionSelect = buyerForm.querySelector('select[name="region"]');
  const provinceSelect = buyerForm.querySelector('select[name="province"]');
  const citySelect = buyerForm.querySelector('select[name="city"]');
  const barangaySelect = buyerForm.querySelector('select[name="barangay"]');

  fetch('/api/regions')
    .then(res => res.json())
    .then(regions => {
      regionSelect.innerHTML = '<option value="">Select Region</option>';
      regions.forEach(r => {
        const opt = document.createElement('option');
        opt.value = r;
        opt.textContent = r;
        regionSelect.appendChild(opt);
      });
    });

  regionSelect.addEventListener('change', () => {
    const region = regionSelect.value;
    provinceSelect.innerHTML = '<option value="">Select Province</option>';
    citySelect.innerHTML = '<option value="">Select City</option>';
    barangaySelect.innerHTML = '<option value="">Select Barangay</option>';
    if(!region) return;
    fetch(`/api/provinces/${region}`)
      .then(res => res.json())
      .then(provinces => {
        provinces.forEach(p => {
          const opt = document.createElement('option');
          opt.value = p;
          opt.textContent = p;
          provinceSelect.appendChild(opt);
        });
      });
  });

  provinceSelect.addEventListener('change', () => {
    const province = provinceSelect.value;
    citySelect.innerHTML = '<option value="">Select City</option>';
    barangaySelect.innerHTML = '<option value="">Select Barangay</option>';
    if(!province) return;
    fetch(`/api/cities/${province}`)
      .then(res => res.json())
      .then(cities => {
        cities.forEach(c => {
          const opt = document.createElement('option');
          opt.value = c;
          opt.textContent = c;
          citySelect.appendChild(opt);
        });
      });
  });

  citySelect.addEventListener('change', () => {
    const city = citySelect.value;
    barangaySelect.innerHTML = '<option value="">Select Barangay</option>';
    if(!city) return;
    fetch(`/api/barangays/${city}`)
      .then(res => res.json())
      .then(barangays => {
        barangays.forEach(b => {
          const opt = document.createElement('option');
          opt.value = b;
          opt.textContent = b;
          barangaySelect.appendChild(opt);
        });
      });
  });
}
