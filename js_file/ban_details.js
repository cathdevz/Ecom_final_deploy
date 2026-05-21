// =========================
// Modal JavaScript
// =========================

// Custom Confirm Dialog Function
function showCustomConfirm(message, onConfirm, onCancel) {
    // Create modal overlay
    const overlay = document.createElement('div');
    overlay.style.cssText = 'position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,0.5);z-index:10001;display:flex;align-items:center;justify-content:center;';
    
    // Create modal content
    const modal = document.createElement('div');
    modal.style.cssText = `
        background: rgba(40, 40, 40, 0.95);
        border: 2px solid rgba(255,255,255,0.2);
        border-radius: 12px;
        padding: 24px;
        max-width: 400px;
        width: 90%;
        box-shadow: 0 8px 32px rgba(0,0,0,0.5);
        animation: slideIn 0.3s ease-out;
    `;
    
    modal.innerHTML = `
        <style>
            @keyframes slideIn {
                from {
                    opacity: 0;
                    transform: translateY(-20px);
                }
                to {
                    opacity: 1;
                    transform: translateY(0);
                }
            }
        </style>
        <div style="display: flex; align-items: flex-start; gap: 12px;">
            <div style="flex-shrink: 0;">
                <i class="bi bi-question-circle" style="font-size: 24px; color: #f59e0b;"></i>
            </div>
            <div style="flex: 1;">
                <p style="margin: 0; color: #fff; font-size: 14px; line-height: 1.5; word-wrap: break-word;">${message}</p>
            </div>
        </div>
        <div style="display: flex; gap: 8px; justify-content: flex-end; margin-top: 16px;">
            <button id="confirmCancelBtn" type="button" style="
                padding: 8px 16px;
                border-radius: 6px;
                border: 1px solid rgba(255,255,255,0.3);
                background: rgba(255,255,255,0.08);
                color: #fff;
                cursor: pointer;
                font-weight: 500;
                font-size: 12px;
                transition: all 0.2s ease;
            ">Cancel</button>
            <button id="confirmOkBtn" type="button" style="
                padding: 8px 16px;
                border-radius: 6px;
                border: 1px solid rgba(255,255,255,0.3);
                background: rgba(239, 68, 68, 0.2);
                color: #fff;
                cursor: pointer;
                font-weight: 500;
                font-size: 12px;
                transition: all 0.2s ease;
            ">Confirm</button>
        </div>
    `;
    
    overlay.appendChild(modal);
    document.body.appendChild(overlay);
    
    // Handle button clicks
    const okBtn = modal.querySelector('#confirmOkBtn');
    const cancelBtn = modal.querySelector('#confirmCancelBtn');
    
    okBtn.addEventListener('click', () => {
        overlay.remove();
        if (onConfirm) onConfirm();
    });
    
    cancelBtn.addEventListener('click', () => {
        overlay.remove();
        if (onCancel) onCancel();
    });
    
    // Close on overlay click
    overlay.addEventListener('click', (e) => {
        if (e.target === overlay) {
            overlay.remove();
            if (onCancel) onCancel();
        }
    });
    
    // Focus confirm button
    okBtn.focus();
}

// Custom Alert Dialog Function
function showCustomAlert(message, type = 'info') {
    // Create modal overlay
    const overlay = document.createElement('div');
    overlay.style.cssText = 'position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,0.5);z-index:10001;display:flex;align-items:center;justify-content:center;';
    
    // Determine colors based on type
    let bgColor = 'rgba(59, 130, 246, 0.1)';
    let borderColor = 'rgba(59, 130, 246, 0.3)';
    let iconColor = '#3b82f6';
    let iconClass = 'bi-info-circle';
    
    if (type === 'error') {
        bgColor = 'rgba(239, 68, 68, 0.1)';
        borderColor = 'rgba(239, 68, 68, 0.3)';
        iconColor = '#ef4444';
        iconClass = 'bi-exclamation-circle';
    } else if (type === 'success') {
        bgColor = 'rgba(34, 197, 94, 0.1)';
        borderColor = 'rgba(34, 197, 94, 0.3)';
        iconColor = '#22c55e';
        iconClass = 'bi-check-circle';
    }
    
    // Create modal content
    const modal = document.createElement('div');
    modal.style.cssText = `
        background: rgba(40, 40, 40, 0.95);
        border: 2px solid rgba(255,255,255,0.2);
        border-radius: 12px;
        padding: 24px;
        max-width: 400px;
        width: 90%;
        box-shadow: 0 8px 32px rgba(0,0,0,0.5);
        animation: slideIn 0.3s ease-out;
    `;
    
    modal.innerHTML = `
        <style>
            @keyframes slideIn {
                from {
                    opacity: 0;
                    transform: translateY(-20px);
                }
                to {
                    opacity: 1;
                    transform: translateY(0);
                }
            }
        </style>
        <div style="display: flex; align-items: flex-start; gap: 12px;">
            <div style="flex-shrink: 0;">
                <i class="bi ${iconClass}" style="font-size: 24px; color: ${iconColor};"></i>
            </div>
            <div style="flex: 1;">
                <p style="margin: 0; color: #fff; font-size: 14px; line-height: 1.5; word-wrap: break-word;">${message}</p>
            </div>
        </div>
        <div style="display: flex; gap: 8px; justify-content: flex-end; margin-top: 16px;">
            <button id="alertOkBtn" type="button" style="
                padding: 8px 16px;
                border-radius: 6px;
                border: 1px solid rgba(255,255,255,0.3);
                background: ${type === 'error' ? 'rgba(239, 68, 68, 0.2)' : type === 'success' ? 'rgba(34, 197, 94, 0.2)' : 'rgba(59, 130, 246, 0.2)'};
                color: #fff;
                cursor: pointer;
                font-weight: 500;
                font-size: 12px;
                transition: all 0.2s ease;
            ">OK</button>
        </div>
    `;
    
    overlay.appendChild(modal);
    document.body.appendChild(overlay);
    
    // Handle button click
    const okBtn = modal.querySelector('#alertOkBtn');
    okBtn.addEventListener('click', () => {
        overlay.remove();
    });
    
    // Close on overlay click
    overlay.addEventListener('click', (e) => {
        if (e.target === overlay) {
            overlay.remove();
        }
    });
    
    // Focus button
    okBtn.focus();
}

// Wait for DOM to be fully loaded
// Ban Details Modal Handler v1.7
document.addEventListener('DOMContentLoaded', function() {
  // Get modal elements
  const detailModal = document.getElementById("detailModal");
  const closeBtn = document.querySelector("#detailModal .close");
  const modalBody = document.getElementById("modal-body");

  // Check if modal elements exist
  if (!detailModal) {
    console.error("Modal element with ID 'detailModal' not found");
    return;
  }

  if (!modalBody) {
    console.error("Modal body element with ID 'modal-body' not found");
    return;
  }

  // Function to open modal and inject content
  function openModal(content) {
    modalBody.innerHTML = content;
    detailModal.style.display = "flex";
    detailModal.style.alignItems = "center";
    detailModal.style.justifyContent = "center";
    // Constrain modal width and set height
    const modalContent = detailModal.querySelector('.modal-content');
    if (modalContent) {
      modalContent.style.maxWidth = "550px";
      modalContent.style.width = "90%";
      modalContent.style.maxHeight = "90vh";
      modalContent.style.background = "#0b0c0d";
      modalContent.style.opacity = "1";
    }
    detailModal.style.backgroundColor = "rgba(0, 0, 0, 0.72)";
    modalBody.style.background = "#111214";
  }

  // Close modal when X button is clicked
  if (closeBtn) {
    closeBtn.addEventListener("click", () => {
      detailModal.style.display = "none";
    });
  }

  // Close modal when clicking outside modal content
  window.addEventListener("click", (event) => {
    if (event.target === detailModal) {
      detailModal.style.display = "none";
    }
  });

  // Example trigger function (not required, but kept)
  function showSellerDetails(name, email, phone) {
    const content = `
      <h3>${name}</h3>
      <p><strong>Email:</strong> ${email}</p>
      <p><strong>Phone:</strong> ${phone}</p>
    `;
    openModal(content);
  }

  // =========================
  // CLICKABLE ROW MODAL VIEW
  // =========================

  // Select all clickable rows
  const clickableRows = document.querySelectorAll(".seller-table-row.open-ban");

  clickableRows.forEach(row => {
    row.addEventListener("click", (e) => {
      // Don't open modal if clicking on action buttons or their container
      if (e.target.closest('.action-buttons') || e.target.closest('button')) {
        return;
      }
      
      e.stopPropagation();

      // Get only the data that's visible in the table
      const reportId = row.dataset.reportId || "N/A";
      const reportedUserId = row.dataset.reportedUserId || "N/A";
      const reportedByUserId = row.dataset.reportedByUserId || "N/A";
      const reportedEmail = row.dataset.reportedEmail || "N/A";
      const reportedRole = row.dataset.reportedRole || "N/A";
      const reporterNames = (row.dataset.reporterNames && row.dataset.reporterNames.trim()) ? row.dataset.reporterNames : "";
      const reporterEmails = (row.dataset.reporterEmails && row.dataset.reporterEmails.trim()) ? row.dataset.reporterEmails : "";
      const reporterName = row.dataset.reporterName || (reporterNames ? reporterNames.split(',')[0].trim() : (reportedByUserId !== "N/A" ? `User #${reportedByUserId}` : "Unknown Reporter"));
      const reporterEmail = row.dataset.reporterEmail || (reporterEmails ? reporterEmails.split(',')[0].trim() : "");
      const description = row.dataset.description || "No description";
      const reason = row.dataset.reason || "No reason provided";
      const createdAt = row.dataset.createdAt || "Unknown Date";
      const status = row.dataset.status || "N/A";
      const name = row.dataset.name || "Unknown User";
      
      // Check if this is simple or normal mode
      const isSimpleMode = row.dataset.ssr === '1';
      
      // Build modal content with better design
      let content = `
        <div class="modal-header-custom" style="padding: 0.5rem 0.75rem;">
          <div class="modal-title-section">
            <h4 class="modal-title-custom" style="font-size: 1rem; margin: 0;">
              <i class="bi bi-exclamation-triangle-fill text-warning me-2"></i>
              Report Details
            </h4>
          </div>
          <button type="button" class="btn-close-custom" onclick="document.getElementById('detailModal').style.display='none'" style="width: 32px; height: 32px;">
            <i class="bi bi-x-lg"></i>
          </button>
        </div>
        
        <div class="modal-body-custom" style="max-height: 80vh; overflow-y: auto;">
      `;
      
      if (isSimpleMode) {
        // Simple Mode - compact single card layout
        content += `
          <!-- Consolidated Information Card -->
          <div class="info-card" style="margin: 1rem; border-radius: 8px; background: #16181b; border: 1px solid rgba(255,255,255,0.04);">
            <div class="info-card-body" style="padding: 1.25rem; background: #111214;">
              <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; font-size: 0.95rem;">
                <div><span style="color: #666; font-size: 0.75rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px;">NAME</span><br><span style="font-size: 1rem; margin-top: 0.5rem; font-weight: 500;">${name}</span></div>
                <div><span style="color: #666; font-size: 0.75rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px;">EMAIL</span><br><span style="font-size: 0.95rem; margin-top: 0.5rem; word-break: break-all;">${reportedEmail}</span></div>
                <div><span style="color: #666; font-size: 0.75rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px;">USER ID</span><br><span style="font-size: 0.95rem; margin-top: 0.5rem;">${reportedUserId}</span></div>
                <div><span style="color: #666; font-size: 0.75rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px;">ROLE</span><br><span style="font-size: 0.95rem; margin-top: 0.5rem;">${reportedRole}</span></div>
                <div style="grid-column: 1/-1;"><span style="color: #666; font-size: 0.75rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px;">REASON</span><br><span style="font-size: 0.95rem; margin-top: 0.5rem; line-height: 1.5;">${reason}</span></div>
                <div style="grid-column: 1/-1;"><span style="color: #666; font-size: 0.75rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px;">REPORTER</span><br><span style="font-size: 0.95rem; margin-top: 0.5rem; line-height: 1.5;">${reporterName} (${reporterEmail})</span></div>
              </div>
            </div>
          </div>
        `;
      } else {
        // Normal Mode - compact single card layout
        const reportCountElement = row.querySelector('div:first-child span')?.textContent || "N/A";
        const reportCount = parseInt(reportCountElement) || 0;
        const reporters = reporterNames || (reportedByUserId !== "N/A" ? `User #${reportedByUserId}` : "Reporter information not available");
        
        // Determine count class for styling
        let countClass = 'count-3'; // default to red
        if (reportCount === 1) countClass = 'count-1';
        else if (reportCount === 2) countClass = 'count-2';
        
        content += `
          <!-- Consolidated Information Card -->
          <div class="info-card" style="margin: 1rem; border-radius: 8px; background: #16181b; border: 1px solid rgba(255,255,255,0.04);">
            <div class="info-card-body" style="padding: 1.25rem; background: #111214;">
              <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; font-size: 0.95rem;">
                <div><span style="color: #666; font-size: 0.75rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px;">REPORTS</span><br><span class="report-count ${countClass}" style="font-size: 1rem; margin-top: 0.5rem;">${reportCountElement}</span></div>
                <div><span style="color: #666; font-size: 0.75rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px;">NAME</span><br><span style="font-size: 1rem; margin-top: 0.5rem; font-weight: 500;">${name}</span></div>
                <div style="grid-column: 1/-1;"><span style="color: #666; font-size: 0.75rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px;">EMAIL</span><br><span style="font-size: 0.95rem; margin-top: 0.5rem; word-break: break-all;">${reportedEmail}</span></div>
                <div style="grid-column: 1/-1;"><span style="color: #666; font-size: 0.75rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px;">REASONS</span><br><span style="font-size: 0.95rem; margin-top: 0.5rem; line-height: 1.5;">${reason}</span></div>
                <div style="grid-column: 1/-1;"><span style="color: #666; font-size: 0.75rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px;">REPORTERS</span><br><span style="font-size: 0.95rem; margin-top: 0.5rem; line-height: 1.5;">${reporters}${reporterEmails ? '<br><span style="color: #999; font-size: 0.85rem;">' + reporterEmails + '</span>' : ''}</span></div>
              </div>
            </div>
          </div>
        `;
      }
      
      content += `
          <!-- Action Buttons -->
          <div class="modal-actions" style="padding: 0.75rem; gap: 0.5rem;">
            <button class="btn btn-warning" onclick="sendWarningToUser('${reportedUserId}', '${name}', this)" style="padding: 0.5rem 1rem; font-size: 0.9rem;">
              <i class="bi bi-exclamation-triangle me-2"></i>
              Send Warning
            </button>
          </div>
        </div>
      `;

      // Add send warning function to global scope
      if (typeof window.sendWarningToUser === 'undefined') {
        window.sendWarningToUser = async function(userId, userName, button) {
          showCustomConfirm(`Are you sure you want to send a warning email to ${userName} (ID: ${userId})?`, async () => {
            // Show loading state
            const warningBtn = button || event.target;
            const originalText = warningBtn.innerHTML;
            warningBtn.innerHTML = '<i class="bi bi-hourglass-split me-2"></i> Sending...';
            warningBtn.disabled = true;
            
            try {
              // Send warning email via API
              const response = await fetch('/api/send-warning', {
                method: 'POST',
                credentials: 'same-origin',
                headers: {
                  'Content-Type': 'application/json',
                  'X-Requested-With': 'XMLHttpRequest'
                },
                body: JSON.stringify({
                  user_id: parseInt(userId),
                  user_name: userName,
                  warning_type: 'report_warning'
                })
              });
              
              const result = await response.json();
              
              if (!response.ok || !result.success) {
                const errorMessage = (result && result.error) ? result.error : `HTTP error! status: ${response.status}`;
                throw new Error(errorMessage);
              }
              
              showCustomAlert(`Warning email has been sent to ${userName} (ID: ${userId})`, 'success');
              
              // Optional: Close modal after sending
              document.getElementById('detailModal').style.display = 'none';
              
            } catch (error) {
              console.error('Error sending warning:', error);
              showCustomAlert(`Failed to send warning: ${error.message}`, 'error');
            } finally {
              // Restore button state
              warningBtn.innerHTML = originalText;
              warningBtn.disabled = false;
            }
          });
        };
      }

      // Open modal with content
      openModal(content);
    });
  });
});
