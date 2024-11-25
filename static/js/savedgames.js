document.addEventListener('DOMContentLoaded', () => {
    // Handle flash messages
    const showFlashMessage = (message, category) => {
        const flashes = document.querySelector('.flashes');
        flashes.innerHTML = '';
        const flash = document.createElement('div');
        flash.className = `flash ${category}`;
        flash.textContent = message;
        flashes.appendChild(flash);
    };

    // Delete confirmation
    const handleDelete = (event) => {
        if (!confirm('Are you sure you want to delete this save?')) {
            event.preventDefault();
        }
    };

    // Add delete confirmation to all delete buttons
    document.querySelectorAll('.action-button.delete').forEach(button => {
        button.addEventListener('click', handleDelete);
    });
});