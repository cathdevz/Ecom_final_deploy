// Super Admin Dashboard - Main Dashboard Page
document.addEventListener('DOMContentLoaded', function() {
  updateStats();
});

function updateStats() {
  document.getElementById('pending-sellers').textContent = sampleData.sellers.pending.length;
  document.getElementById('pending-products').textContent = sampleData.products.pending.length;
  document.getElementById('pending-riders').textContent = sampleData.riders.pending.length;
  document.getElementById('violations').textContent = sampleData.violations.pending.length;
}