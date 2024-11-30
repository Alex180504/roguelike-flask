document.addEventListener('DOMContentLoaded', () => {
    const tabs = document.querySelectorAll('.tab-button');
    const tables = document.querySelectorAll('.leaderboard-table');
    
    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            // Remove active class from all tabs and tables
            tabs.forEach(t => t.classList.remove('active'));
            tables.forEach(t => t.classList.remove('active'));
            
            // Add active class to clicked tab and corresponding table
            tab.classList.add('active');
            document.getElementById(`${tab.dataset.tab}-leaderboard`).classList.add('active');
        });
    });
});