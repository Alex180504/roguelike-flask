document.addEventListener('DOMContentLoaded', () => {
    const tabs = document.querySelectorAll('.tab-button');
    const tables = document.querySelectorAll('.leaderboard-table');
    
    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            tabs.forEach(t => t.classList.remove('active'));
            tables.forEach(t => t.classList.remove('active'));
            tab.classList.add('active');
            document.getElementById(`${tab.dataset.tab}-leaderboard`).classList.add('active');
        });
    });
});