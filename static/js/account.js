function validatePasswordChange() {
    const currentPassword = document.getElementById('current_password').value;
    const newPassword = document.getElementById('new_password').value;
    const confirmPassword = document.getElementById('confirm_password').value;

    if (!currentPassword || !newPassword || !confirmPassword) {
        showFlashMessage('All fields are required.', 'error');
        return false;
    }

    if (newPassword !== confirmPassword) {
        showFlashMessage('New passwords do not match.', 'error');
        return false;
    }

    const passwordRegex = /^(?=.*[A-Z])(?=.*[a-z])(?=.*[0-9])(?=.*[!@#$%^&*(),.?":{}|<>-_]).{8,}$/;
    if (!passwordRegex.test(newPassword)) {
        showFlashMessage('Password must be at least 8 characters long and include uppercase, lowercase, number and special character.', 'error');
        return false;
    }

    return true;
}

function confirmTester() {
    const checkbox = document.getElementById('is_tester');
    if (!checkbox.checked) return false;
    
    return confirm(
        'WARNING: This action cannot be undone!\n\n' +
        'Setting your account as a testing account will:\n' +
        '- Give this account access to geme debug features, like editing stats and spawning objects\n' +
        '- Exclude your scores from leaderboards\n' +
        '- This cannot be reversed\n\n' +
        'Are you sure you want to continue?'
    );
}

function confirmDelete() {
    return confirm(
        'WARNING: This action cannot be undone!\n\n' +
        'Deleting your account will:\n' +
        '- Remove all your game data\n' +
        '- Remove all your saved games\n' +
        '- Delete your account permanently\n\n' +
        'Are you sure you want to delete your account?'
    );
}

function showFlashMessage(message, category) {
    const flashes = document.querySelector('.flashes');
    flashes.innerHTML = '';
    const flash = document.createElement('div');
    flash.className = `flash ${category}`;
    flash.textContent = message;
    flashes.appendChild(flash);
}