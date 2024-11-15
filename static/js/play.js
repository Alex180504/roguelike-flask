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
    
    socket.on('response', (data) => {
        console.log(data.message);
    });

    socket.on('update', (data) => {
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

        // Update other UI elements
        document.getElementById('event-log').textContent = data.event_log;
        document.getElementById('inventory').textContent = data.inventory;
        document.getElementById('enemy-info').textContent = 
            `Enemy: ${data.enemy_name} HP: ${data.enemy_hp}/${data.enemy_max_hp} Stamina: ${data.enemy_stamina}/${data.enemy_max_stamina}`;
        document.getElementById('player-info').textContent = 
            `HP: ${data.player_hp}/${data.player_max_hp} Stamina: ${data.player_stamina}/${data.player_max_stamina} XP: ${data.xp}/${data.xp_to_next_level} Character level: ${data.character_level} Dungeon level: ${data.dungeon_level}`;
    });
});

// CREDIT: https://stackoverflow.com/users/86421/jeff
// SOURCE: https://stackoverflow.com/questions/783899/how-can-i-count-text-lines-inside-an-dom-element-can-i
function countLines(target) {
    var style = window.getComputedStyle(target, null);
    var height = parseInt(style.getPropertyValue("height"));
    var font_size = parseInt(style.getPropertyValue("font-size"));
    var line_height = parseInt(style.getPropertyValue("line-height"));
    var box_sizing = style.getPropertyValue("box-sizing");

    if(isNaN(line_height)) line_height = font_size * 1.2;

    if(box_sizing=='border-box')
    {
        var padding_top = parseInt(style.getPropertyValue("padding-top"));
        var padding_bottom = parseInt(style.getPropertyValue("padding-bottom"));
        var border_top = parseInt(style.getPropertyValue("border-top-width"));
        var border_bottom = parseInt(style.getPropertyValue("border-bottom-width"));
        height = height - padding_top - padding_bottom - border_top - border_bottom
    }
    var lines = Math.ceil(height / line_height);    
    return lines;
}
// END CREDIT