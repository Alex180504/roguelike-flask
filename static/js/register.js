// static/js/register.js

function showFlashMessage(message, category) {
    const flashes = document.querySelector('.flashes');
    const flash = document.createElement('div');
    flash.className = `flash ${category}`;
    flash.textContent = message;
    flashes.appendChild(flash);
}

function validateEmail(email) {
    const emailRegex = /^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$/;
    return emailRegex.test(email);
}

function validatePassword(password) {
    const passwordRegex = /^(?=.*[A-Z])(?=.*[a-z])(?=.*[0-9])(?=.*[!@#$%^&*(),.?":{}|<>]).{8,}$/;
    return passwordRegex.test(password);
}

function validateForm() {
    const username = document.getElementById('username').value;
    const email = document.getElementById('email').value;
    const password = document.getElementById('password').value;
    let valid = true;

    if (!username || !email || !password) {
        showFlashMessage('All fields are required.', 'error');
        valid = false;
    }

    if (!validateEmail(email)) {
        showFlashMessage('Invalid email address.', 'error');
        valid = false;
    }

    if (!validatePassword(password)) {
        showFlashMessage('Password must be at least 8 characters long and include an uppercase letter, a lowercase letter, a number, and a special character.', 'error');
        valid = false;
    }

    return valid;
}