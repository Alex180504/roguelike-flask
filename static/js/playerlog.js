document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('.delete-btn').forEach(btn => {
        btn.addEventListener('click', async (e) => {
            if (confirm('Are you sure you want to delete this game record?')) {
                const row = e.target.closest('tr');
                const gameId = row.dataset.gameId;
                
                try {
                    const response = await fetch('/playerlog/', {
                        method: 'DELETE',
                        headers: {
                            'Content-Type': 'application/json'
                        },
                        body: JSON.stringify({
                            game_id: gameId
                        })
                    });
                    
                    if (response.ok) {
                        row.remove();
                        if (document.querySelector('.game-log tbody').children.length === 0) {
                            location.reload(); // Refresh to show "no games" message
                        }
                    }
                } catch (error) {
                    console.error('Error deleting game record:', error);
                    alert('Failed to delete game record');
                }
            }
        });
    });
});