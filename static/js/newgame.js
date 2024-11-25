function validateForm() {
    const characterName = document.getElementById('character_name').value;
    
    if (!characterName) {
        showFlashMessage('Character name is required.', 'error');
        return false;
    }
    
    if (characterName.length < 2 || characterName.length > 20) {
        showFlashMessage('Character name must be between 2 and 20 characters.', 'error');
        return false;
    }
    
    return true;
}

function showFlashMessage(message, category) {
    const flashes = document.querySelector('.flashes');
    flashes.innerHTML = '';
    const flash = document.createElement('div');
    flash.className = `flash ${category}`;
    flash.textContent = message;
    flashes.appendChild(flash);
}