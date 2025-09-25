// Main JavaScript for Shuttle Allocation System

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // File upload drag and drop
    const fileUploadArea = document.querySelector('.file-upload-area');
    if (fileUploadArea) {
        ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
            fileUploadArea.addEventListener(eventName, preventDefaults, false);
        });

        ['dragenter', 'dragover'].forEach(eventName => {
            fileUploadArea.addEventListener(eventName, highlight, false);
        });

        ['dragleave', 'drop'].forEach(eventName => {
            fileUploadArea.addEventListener(eventName, unhighlight, false);
        });

        fileUploadArea.addEventListener('drop', handleDrop, false);
    }

    // Auto-refresh dashboard metrics
    if (window.location.pathname === '/') {
        setInterval(refreshDashboardMetrics, 30000); // Refresh every 30 seconds
    }

    // Initialize charts if Chart.js is available
    if (typeof Chart !== 'undefined') {
        initializeCharts();
    }
});

function preventDefaults(e) {
    e.preventDefault();
    e.stopPropagation();
}

function highlight(e) {
    e.target.classList.add('dragover');
}

function unhighlight(e) {
    e.target.classList.remove('dragover');
}

function handleDrop(e) {
    const dt = e.dataTransfer;
    const files = dt.files;
    
    if (files.length > 0) {
        const fileInput = document.querySelector('input[type="file"]');
        if (fileInput) {
            fileInput.files = files;
            // Trigger change event
            const event = new Event('change', { bubbles: true });
            fileInput.dispatchEvent(event);
        }
    }
}

function refreshDashboardMetrics() {
    fetch('/api/dashboard-metrics/')
        .then(response => response.json())
        .then(data => {
            // Update metric cards
            updateMetricCard('total-passengers', data.total_passengers);
            updateMetricCard('total-routes', data.total_routes);
            updateMetricCard('total-schedules', data.total_schedules);
            updateMetricCard('pending-allocations', data.pending_allocations);
        })
        .catch(error => console.error('Error refreshing metrics:', error));
}

function updateMetricCard(elementId, value) {
    const element = document.getElementById(elementId);
    if (element) {
        element.textContent = value;
        element.classList.add('fade-in');
        setTimeout(() => element.classList.remove('fade-in'), 500);
    }
}

function initializeCharts() {
    // Allocation by Route Chart
    const allocationChartCanvas = document.getElementById('allocationChart');
    if (allocationChartCanvas) {
        const ctx = allocationChartCanvas.getContext('2d');
        new Chart(ctx, {
            type: 'bar',
            data: {
                labels: window.chartData?.labels || [],
                datasets: [{
                    label: 'Passengers Allocated',
                    data: window.chartData?.data || [],
                    backgroundColor: 'rgba(13, 110, 253, 0.8)',
                    borderColor: 'rgba(13, 110, 253, 1)',
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });
    }

    // Cost Distribution Chart
    const costChartCanvas = document.getElementById('costChart');
    if (costChartCanvas) {
        const ctx = costChartCanvas.getContext('2d');
        new Chart(ctx, {
            type: 'pie',
            data: {
                labels: window.costData?.labels || [],
                datasets: [{
                    data: window.costData?.data || [],
                    backgroundColor: [
                        '#FF6384',
                        '#36A2EB',
                        '#FFCE56',
                        '#4BC0C0',
                        '#9966FF',
                        '#FF9F40'
                    ]
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false
            }
        });
    }

    // Forecast Chart
    const forecastChartCanvas = document.getElementById('forecastChart');
    if (forecastChartCanvas) {
        const ctx = forecastChartCanvas.getContext('2d');
        new Chart(ctx, {
            type: 'line',
            data: {
                labels: window.forecastData?.dates || [],
                datasets: [{
                    label: 'Predicted Demand',
                    data: window.forecastData?.predictions || [],
                    borderColor: 'rgba(13, 110, 253, 1)',
                    backgroundColor: 'rgba(13, 110, 253, 0.1)',
                    fill: true
                }, {
                    label: 'Confidence Upper',
                    data: window.forecastData?.upper || [],
                    borderColor: 'rgba(255, 99, 132, 0.5)',
                    backgroundColor: 'transparent',
                    borderDash: [5, 5]
                }, {
                    label: 'Confidence Lower',
                    data: window.forecastData?.lower || [],
                    borderColor: 'rgba(255, 99, 132, 0.5)',
                    backgroundColor: 'transparent',
                    borderDash: [5, 5]
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });
    }
}

// Utility functions
function showLoading(elementId) {
    const element = document.getElementById(elementId);
    if (element) {
        element.innerHTML = '<div class="spinner-border spinner-border-sm" role="status"></div> Loading...';
    }
}

function hideLoading(elementId, originalContent) {
    const element = document.getElementById(elementId);
    if (element) {
        element.innerHTML = originalContent;
    }
}

function showNotification(message, type = 'info') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    const container = document.querySelector('.container');
    if (container) {
        container.insertBefore(alertDiv, container.firstChild);
        
        // Auto-dismiss after 5 seconds
        setTimeout(() => {
            if (alertDiv.parentNode) {
                alertDiv.remove();
            }
        }, 5000);
    }
}

// Export functions for global use
window.ShuttleSystem = {
    showLoading,
    hideLoading,
    showNotification,
    refreshDashboardMetrics
};