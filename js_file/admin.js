// Tab switching logic
document.addEventListener("DOMContentLoaded", () => {
  const links = document.querySelectorAll(".sidebar nav a");
  const sections = document.querySelectorAll(".tab-section");

  links.forEach(link => {
    link.addEventListener("click", e => {
      e.preventDefault();

      // Remove active from all
      links.forEach(l => l.classList.remove("active"));
      sections.forEach(sec => sec.classList.remove("active"));

      // Add active to clicked
      link.classList.add("active");
      const target = document.querySelector(link.getAttribute("href"));
      if (target) target.classList.add("active");
    });
  });
});
