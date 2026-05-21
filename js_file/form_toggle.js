// Form toggling functionality
document.addEventListener('DOMContentLoaded', function() {
  
  // Form elements
  const toggleProfileBtn = document.getElementById('toggleProfileForm');
  const togglePasswordBtn = document.getElementById('togglePasswordForm');
  const profileForm = document.getElementById('profileForm');
  const passwordForm = document.getElementById('passwordForm');
  const cancelProfileBtn = document.getElementById('cancelProfileForm');
  const cancelPasswordBtn = document.getElementById('cancelPasswordForm');
  let activeForm = null;

  function showProfileForm() {
    // If already active, hide it
    if (activeForm === 'profile') {
      hideAllForms();
      return;
    }
    
    // First hide all forms
    hideAllForms();
    
    // Set active form
    activeForm = 'profile';
    
    // Update button states
    if (toggleProfileBtn) toggleProfileBtn.classList.add('active');
    if (togglePasswordBtn) togglePasswordBtn.classList.remove('active');
    
    // Show profile form with animation
    if (profileForm) profileForm.classList.add('visible');
  }

  function showPasswordForm() {
    // If already active, hide it
    if (activeForm === 'password') {
      hideAllForms();
      return;
    }
    
    // First hide all forms
    hideAllForms();
    
    // Set active form
    activeForm = 'password';
    
    // Update button states
    if (togglePasswordBtn) togglePasswordBtn.classList.add('active');
    if (toggleProfileBtn) toggleProfileBtn.classList.remove('active');
    
    // Reset password form to step 1
    const passwordStep1 = document.getElementById('passwordStep1');
    const passwordStep2 = document.getElementById('passwordStep2');
    if (passwordStep1 && passwordStep2) {
      passwordStep2.style.display = 'none';
      passwordStep1.style.display = 'block';
      passwordStep1.reset();
    }
    
    // Show password form with animation
    if (passwordForm) passwordForm.classList.add('visible');
  }

  function hideAllForms() {
    // Reset forms
    if (profileForm) profileForm.classList.remove('visible');
    if (passwordForm) passwordForm.classList.remove('visible');
    
    // Reset active form
    activeForm = null;
    
    // Reset button states
    if (toggleProfileBtn) toggleProfileBtn.classList.remove('active');
    if (togglePasswordBtn) togglePasswordBtn.classList.remove('active');
  }
  
  // Event listeners
  if (toggleProfileBtn) {
    toggleProfileBtn.addEventListener('click', showProfileForm);
  }
  
  if (togglePasswordBtn) {
    togglePasswordBtn.addEventListener('click', showPasswordForm);
  }
  
  if (cancelProfileBtn) {
    cancelProfileBtn.addEventListener('click', function(e) {
      e.preventDefault();
      hideAllForms();
    });
  }
  
  if (cancelPasswordBtn) {
    cancelPasswordBtn.addEventListener('click', function(e) {
      e.preventDefault();
      hideAllForms();
    });
  }
  
  // Close forms with ESC key
  document.addEventListener('keydown', function(e) {
    if (e.key === 'Escape') {
      hideAllForms();
    }
  });
  
  // Hide all forms by default
  hideAllForms();
  
  // Avatar preview on file select
  const avatarInput = document.getElementById('avatarInput');
  if (avatarInput) {
    avatarInput.addEventListener('change', function(e) {
      const file = e.target.files[0];
      if (file) {
        const reader = new FileReader();
        reader.onload = function(event) {
          const avatarImg = document.querySelector('.avatar-img');
          if (avatarImg) {
            avatarImg.src = event.target.result;
          }
        };
        reader.readAsDataURL(file);
      }
    });
  }
  
  // Form validation
  document.querySelectorAll('form').forEach(form => {
    form.addEventListener('submit', function(e) {
      if (!form.checkValidity()) {
        e.preventDefault();
        e.stopPropagation();
      }
      form.classList.add('was-validated');
    });
  });
});
