// static/js/login.js

function showFlashMessage(message, category) {
    const flashes = document.querySelector('.flashes');
    const flash = document.createElement('div');
    flash.className = `flash ${category}`;
    flash.textContent = message;
    flashes.appendChild(flash);
}

function validateForm() {
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;
    let valid = true;

    if (!username || !password) {
        showFlashMessage('All fields are required.', 'error');
        valid = false;
    }

    return valid;
}