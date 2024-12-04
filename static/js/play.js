document.addEventListener('DOMContentLoaded', (event) => {
    const socket = io.connect(location.protocol + '//' + document.domain + ':' + location.port + '/play');
    let inputLocked = false;  // Add input lock flag
    const loadingScreen = document.getElementById('loading-screen');

    // Calculate visible map size based on container and font size
    function calculateMapDimensions() {
        const gameScreen = document.querySelector('.game-screen');
        const display = document.querySelector('.ascii-display');
        const style = window.getComputedStyle(display);
        
        // Get font dimensions in pixels
        const fontSize = parseInt(style.fontSize);
        const charWidth = fontSize * 0.6;
        const charHeight = fontSize;
        
        // Calculate available space accounting for padding
        const availWidth = gameScreen.clientWidth - 20; // 10px padding on each side
        const availHeight = gameScreen.clientHeight - 20;
        
        // Calculate characters that can fit
        const cols = Math.floor(availWidth / charWidth);
        const rows = Math.floor(availHeight / charHeight);
        
        return {width: cols, height: rows};
    }

    function setLoading(isLoading) {
        if (isLoading) {
            loadingScreen.classList.add('loading');
        } else {
            loadingScreen.classList.remove('loading');
        }
    }

    // Initial dimensions
    let mapDimensions = calculateMapDimensions();

    // Show loading immediately on page load
    setLoading(true);

    // Update dimensions on resize
    window.addEventListener('resize', () => {
        mapDimensions = calculateMapDimensions();
        if (!inputLocked) {  // Only send if not locked
            socket.emit('input', {
                action: null,
                width: mapDimensions.width,
                height: mapDimensions.height
            });
        }
    });

    // Handle key events
    document.addEventListener('keydown', (event) => {
        if (inputLocked) {  // Ignore input while locked
            return;
        }

        let action;
        switch (event.key) {
            case 'w': case 'ArrowUp': action = 'up'; break;
            case 'a': case 'ArrowLeft': action = 'left'; break;
            case 's': case 'ArrowDown': action = 'down'; break;
            case 'd': case 'ArrowRight': action = 'right'; break;
            case 'z': action = 'z'; break;
            case 'x': action = 'x'; break;
            case 'f': action = 'f'; break;
            case '1': case '2': case '3': action = event.key; break;
            // DEBUG ONLY, WILL BE DISABLED IN PROD
            case 'h': action = 'h'; break;
            case 'j': action = 'j'; break;
            case 'l': action = 'l'; break;
            case 't': action = 't'; break;
            // ----------------
            default: return;
        }

        inputLocked = true;  // Lock input before sending
        socket.emit('input', {
            action: action,
            width: mapDimensions.width,
            height: mapDimensions.height
        });
    });

    // Connection handling
    socket.on('connect', () => {
        console.log('Connected to game server');
        // Request initial state
        socket.emit('init', {
            width: mapDimensions.width,
            height: mapDimensions.height
        });
    });

    // Add explicit init response handler
    socket.on('init_complete', () => {
        setLoading(false);
        socket.emit('input', {
            action: null,
            width: mapDimensions.width,
            height: mapDimensions.height
        });
    });

    socket.on('loading_state', (data) => {
        setLoading(data.loading);
        if (data.message) {
            document.querySelector('.loading-text').textContent = data.message;
        }
    });

    socket.on('update', (data) => {
        console.log('Received state:', data); // Debug
        setLoading(false);
        // Update game display
        const gameDisplay = document.getElementById('game-display');
        gameDisplay.innerHTML = '';
        
        data.game_display.forEach(row => {
            const rowElement = document.createElement('div');
            row.forEach(cell => {
                const span = document.createElement('span');
                span.textContent = cell.char;
                span.style.color = cell.color;
                rowElement.appendChild(span);
            });
            gameDisplay.appendChild(rowElement);
        });
    
        // Update event log
        const eventLog = document.getElementById('event-log');
        eventLog.innerHTML = '';
        if (data.event_log && data.event_log.length > 0) {
            data.event_log.forEach(logEntry => {
                const msgElement = document.createElement('p');
                msgElement.className = 'event-message new';
                
                // Each log entry is an array of colored text segments
                if (Array.isArray(logEntry)) {
                    logEntry.forEach(segment => {
                        const span = document.createElement('span');
                        span.textContent = segment.text;
                        if (segment.color) {
                            span.style.color = segment.color;
                        }
                        msgElement.appendChild(span);
                    });
                    // Add message to log
                    eventLog.insertBefore(msgElement, eventLog.firstChild);
                }
            });
            
            // Limit log size
            while (eventLog.children.length > 100) {
                eventLog.removeChild(eventLog.lastChild);
            }
            
            // Update message styling
            Array.from(eventLog.getElementsByClassName('new'))
                .slice(1)
                .forEach(el => el.classList.remove('new'));
        }

        // Update other UI elements
        document.getElementById('inventory').textContent = data.inventory;
        // document.getElementById('enemy-info').textContent = 
        //     `Enemy: ${data.enemy_name} HP: ${data.enemy_hp}/${data.enemy_max_hp} Stamina: ${data.enemy_stamina}/${data.enemy_max_stamina}`;
        // document.getElementById('player-info').textContent = 
        //     `HP: ${data.player_hp}/${data.player_max_hp} Stamina: ${data.player_stamina}/${data.player_max_stamina} XP: ${data.xp}/${data.xp_to_next_level} Character level: ${data.character_level} Score: ${data.score} Dungeon level: ${data.dungeon_level}`;
        
const inventory = document.getElementById('inventory');
    const oldSelectedItem = inventory.querySelector('.selected-item');
    const oldScrollTop = inventory.scrollTop;
    inventory.innerHTML = '';
    
    data.inventory_lines.forEach(line => {
        const p = document.createElement('p');
        if (Array.isArray(line)) {
            line.forEach(segment => {
                const span = document.createElement('span');
                span.textContent = segment.text;
                span.style.color = segment.color;
                // Add selected-item class if this is the selected item
                if (segment.text.startsWith('>')) {
                    p.classList.add('selected-item');
                }
                p.appendChild(span);
            });
        }
        inventory.appendChild(p);
    });

    // Handle scrolling to keep selected item visible
    // const selectedItem = inventory.querySelector('.selected-item');
    // if (selectedItem) {
    //     const itemRect = selectedItem.getBoundingClientRect();
    //     const containerRect = inventory.getBoundingClientRect();
        
    //     // Check if selected item is outside visible area
    //     if (itemRect.top < containerRect.top || itemRect.bottom > containerRect.bottom) {
    //         selectedItem.scrollIntoView({
    //             behavior: 'smooth',
    //             block: 'center'
    //         });
    //     } else {
    //         // Maintain scroll position if selection didn't change
    //         inventory.scrollTop = oldScrollTop;
    //     }
    // }

    
        inputLocked = false;

        // Update enemy info
        const enemyInfo = document.getElementById('enemy-info');
        if (data.enemy_visible) {
            enemyInfo.style.display = 'inline';
            enemyInfo.querySelector('.enemy-name').textContent = data.enemy_name;
            enemyInfo.querySelector('.enemy-hp').textContent = data.enemy_hp;
            enemyInfo.querySelector('.enemy-maxhp').textContent = data.enemy_max_hp;
            enemyInfo.querySelector('.enemy-stamina').textContent = data.enemy_stamina;
            enemyInfo.querySelector('.enemy-maxstamina').textContent = data.enemy_max_stamina;
            enemyInfo.querySelector('.enemy-damage').textContent = data.enemy_damage;
            enemyInfo.querySelector('.enemy-defense').textContent = data.enemy_defense;
            console.log('Enemy stats:', {  // Debug
                damage: data.enemy_damage,
                defense: data.enemy_defense
            });
        } else {
            enemyInfo.style.display = 'none';
        }

        // Update player info
        const playerInfo = document.getElementById('player-info');
        playerInfo.querySelector('.player-hp').textContent = data.player_hp;
        playerInfo.querySelector('.player-maxhp').textContent = data.player_max_hp;
        playerInfo.querySelector('.player-stamina').textContent = data.player_stamina;
        playerInfo.querySelector('.player-maxstamina').textContent = data.player_max_stamina;
        playerInfo.querySelector('.player-damage').textContent = data.player_damage;
        playerInfo.querySelector('.player-defense').textContent = data.player_defense;
        playerInfo.querySelector('.player-xp').textContent = data.xp;
        playerInfo.querySelector('.player-nextxp').textContent = data.xp_to_next_level;
        playerInfo.querySelector('.player-level').textContent = data.character_level;
        playerInfo.querySelector('.player-score').textContent = data.score;
        console.log('Player stats:', {  // Debug
            damage: data.player_damage,
            defense: data.player_defense
        });
    });

    // Handle save and quit button
    document.getElementById('button-exit').addEventListener('click', async () => {
        setLoading(true);
        
        try {
            const response = await fetch('/save', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                }
            });
            
            const data = await response.json();
            if (data.success) {
                // Redirect to home after successful save
                window.location.href = '/';
            } else {
                alert('Failed to save game: ' + data.error);
            }
        } catch (error) {
            alert('Error saving game');
        } finally {
            setLoading(false);
        }
    });

    // Handle finish game button
    document.getElementById('button-finish').addEventListener('click', async () => {
        if (confirm('Are you sure you want to finish this game? This cannot be undone.')) {
            setLoading(true);
            
            try {
                const response = await fetch('/finish', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'}
                });
                
                const data = await response.json();
                
                // Show conclusion popup
                alert(
                    `Game Over!\n\n` +
                    `Final Score: ${data.stats.score}\n` +
                    `Levels Cleared: ${data.stats.levels}\n` +
                    `Enemies Defeated: ${data.stats.enemies}\n` +
                    `Items Found: ${data.stats.items}\n` +
                    `Time Played: ${Math.floor(data.stats.time / 60)}m ${data.stats.time % 60}s`
                );
                
                // Redirect to home
                window.location.href = '/';
            } catch (error) {
                alert('Error finishing game');
                setLoading(false);
            }
        }
    });

    // Handle window close/navigation
    window.addEventListener('beforeunload', async (event) => {
        if (socket.connected) {
            // Block unload briefly to allow save
            event.preventDefault();
            event.returnValue = '';
            
            // Try to save
            try {
                await fetch('/save', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    keepalive: true // Ensure request completes even if page unloads
                });
            } catch (e) {
                console.error('Failed to save game state:', e);
            }
        }
    });

    // Handle reconnection
    socket.on('connect', () => {
        console.log('Connected to game server');
        socket.emit('init', {
            width: mapDimensions.width,
            height: mapDimensions.height 
        });
    });

    socket.on('disconnect', () => {
        console.log('Disconnected from server');
        setLoading(true);
    });

    // Add game over handler
    socket.on('game_over', (data) => {
        alert(
            `Game Over - You Died!\n\n` +
            `Final Score: ${data.stats.score}\n` +
            `Levels Cleared: ${data.stats.levels}\n` +
            `Enemies Defeated: ${data.stats.enemies}\n` +
            `Items Found: ${data.stats.items}\n` +
            `Time Played: ${Math.floor(data.stats.time / 60)}m ${data.stats.time % 60}s`
        );
        window.location.href = '/';
    });
});