// Global app utilities

// API helper
window.api = {
    async get(url) {
        const response = await fetch(url);
        return response.json();
    },
    
    async post(url, data) {
        const response = await fetch(url, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(data)
        });
        return response.json();
    }
};

// Format percentage
function formatPercent(value) {
    return (value * 100).toFixed(1) + '%';
}

// Format date
function formatDate(dateString) {
    return new Date(dateString).toLocaleString();
}

// Error handler
window.handleError = function(error) {
    console.error('Error:', error);
    showToast(error.message || 'An error occurred', 'error');
};
