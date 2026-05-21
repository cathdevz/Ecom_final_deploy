document.addEventListener("DOMContentLoaded", () => {
    // Online/Offline toggle
    const toggle = document.getElementById("availability-toggle");
    if (toggle) {
      toggle.addEventListener("change", () => {
        const isOnline = toggle.checked;
        fetch("/update_status", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ online: isOnline })
        })
        .then(res => res.json())
        .then(data => {
          alert("Status updated: " + (isOnline ? "Online" : "Offline"));
        });
      });
    }
  
    // Delivery status buttons
    document.querySelectorAll(".status-btn").forEach(btn => {
      btn.addEventListener("click", () => {
        const status = btn.getAttribute("data-status");
        fetch("/update_order_status", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ status })
        })
        .then(res => res.json())
        .then(data => {
          alert("Order status updated to: " + status);
        });
      });
    });
  });
  