document.addEventListener('DOMContentLoaded', (event) => {
    const socket = io.connect(location.protocol + '//' + document.domain + ':' + location.port + '/play');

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

        const eventLog = document.getElementById('event-log');

        const newEvent = document.createElement('p');
        newEvent.innerHTML = data.event_log.split(' ').map(word => {
            if (word.startsWith('#')) {
                const color = word.substring(1);
                return `<span style="color:${color}">${word}</span>`;
            }
            return word;
        }).join(' ');
        eventLog.prepend(newEvent);

        // Calculate maxEntries based on the current height and font size
        const eventLogHeight = document.getElementsByClassName('event-log')[0].clientHeight;
        const fontSize = parseFloat(window.getComputedStyle(eventLog).fontSize);
        const lineHeight = fontSize * 2.7; // Assuming line height is 1.2 times the font size
        const maxLines = Math.floor(eventLogHeight / lineHeight);

        // Calculate the total number of lines in the event log
        let totalLines = 0;
        Array.from(eventLog.children).forEach(child => {
            totalLines += countLines(child);
        });

        // Limit the number of lines in the event log
        while (totalLines > maxLines) {
            const firstChild = eventLog.lastChild;
            totalLines -= countLines(firstChild);
            eventLog.removeChild(firstChild);
        }

        document.getElementById('inventory').textContent = data.inventory;
        document.getElementById('enemy-info').textContent = `Enemy: ${data.enemy_name} HP: ${data.enemy_hp}/${data.enemy_max_hp} Stamina: ${data.enemy_stamina}/${data.enemy_max_stamina}`;
        document.getElementById('player-info').textContent = `HP: ${data.player_hp}/${data.player_max_hp} Stamina: ${data.player_stamina}/${data.player_max_stamina} XP: ${data.xp}/${data.xp_to_next_level} Character level: ${data.character_level} Dungeon level: ${data.dungeon_level}`;
    });

    document.addEventListener('keydown', (event) => {
        let direction;
        switch (event.key) {
            case 'w':
            case 'ArrowUp':
                direction = 'up';
                break;
            case 'a':
            case 'ArrowLeft':
                direction = 'left';
                break;
            case 's':
            case 'ArrowDown':
                direction = 'down';
                break;
            case 'd':
            case 'ArrowRight':
                direction = 'right';
                break;
            default:
                return; // Ignore other keys
        }

        const gameScreen = document.getElementsByClassName('game-screen')[0];
        const width = gameScreen.clientWidth;
        const height = gameScreen.clientHeight;

        socket.emit('move', { direction: direction, width: width, height: height });
    });

    window.addEventListener('beforeunload', () => {
        socket.disconnect();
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