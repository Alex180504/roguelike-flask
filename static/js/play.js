document.addEventListener('DOMContentLoaded', (event) => {
    const socket = io.connect(location.protocol + '//' + document.domain + ':' + location.port + '/play');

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

    let mapDimensions = calculateMapDimensions();

    // Update dimensions on resize
    window.addEventListener('resize', () => {
        mapDimensions = calculateMapDimensions();
        // Request new map with updated dimensions
        socket.emit('move', {
            direction: null,
            width: mapDimensions.width,
            height: mapDimensions.height
        });
    });

    // Handle key events
    document.addEventListener('keydown', (event) => {
        let direction;
        switch (event.key) {
            case 'w': case 'ArrowUp': direction = 'up'; break;
            case 'a': case 'ArrowLeft': direction = 'left'; break;
            case 's': case 'ArrowDown': direction = 'down'; break;
            case 'd': case 'ArrowRight': direction = 'right'; break;
            default: return;
        }
        socket.emit('move', {
            direction: direction,
            width: mapDimensions.width,  
            height: mapDimensions.height
        });
    });

    // Connection handling
    socket.on('connect', () => {
        console.log('Connected to game server');
        // Send initial dimensions immediately after connecting
        const dims = calculateMapDimensions();
        socket.emit('move', {
            direction: null,
            width: dims.width,
            height: dims.height 
        });
    });

    socket.on('update', (data) => {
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
        if (data.event_log) {
            const msgElement = document.createElement('p');
            msgElement.className = 'event-message new';
            
            // Handle array of colored text segments
            if (Array.isArray(data.event_log)) {
                data.event_log.forEach(segment => {
                    const span = document.createElement('span');
                    span.textContent = segment.text;
                    if (segment.color) {
                        span.style.color = segment.color;
                    }
                    msgElement.appendChild(span);
                });
            }
            // Handle single object format
            else if (typeof data.event_log === 'object' && data.event_log.text) {
                const span = document.createElement('span');
                span.textContent = data.event_log.text;
                if (data.event_log.color) {
                    span.style.color = data.event_log.color;
                }
                msgElement.appendChild(span);
            }
            // Handle plain text
            else {
                msgElement.textContent = data.event_log;
            }
    
            // Add to log
            eventLog.insertBefore(msgElement, eventLog.firstChild);
            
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
        document.getElementById('enemy-info').textContent = 
            `Enemy: ${data.enemy_name} HP: ${data.enemy_hp}/${data.enemy_max_hp} Stamina: ${data.enemy_stamina}/${data.enemy_max_stamina}`;
        document.getElementById('player-info').textContent = 
            `HP: ${data.player_hp}/${data.player_max_hp} Stamina: ${data.player_stamina}/${data.player_max_stamina} XP: ${data.xp}/${data.xp_to_next_level} Character level: ${data.character_level} Dungeon level: ${data.dungeon_level}`;
    });
});