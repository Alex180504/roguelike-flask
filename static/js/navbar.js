document.addEventListener('DOMContentLoaded', () => {
    // Get current path
    const currentPath = window.location.pathname;
    
    // Update active state for nav items
    document.querySelectorAll('.nav-item').forEach(item => {
        if (item.getAttribute('href') === currentPath) {
            item.classList.add('active');
        }
    });
});