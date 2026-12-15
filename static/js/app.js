document.addEventListener('DOMContentLoaded', function() {
    // Initialize sidebar state
    const sidebar = document.querySelector('.sidebar');
    const isCollapsed = localStorage.getItem('sidebarCollapsed') === 'true';
    
    if (isCollapsed) {
        sidebar.classList.add('collapsed');
    }

    // Sidebar toggle functionality
    const toggleBtn = document.querySelector('.toggle-btn');
    if (toggleBtn) {
        toggleBtn.addEventListener('click', toggleSidebar);
    }

    // Theme switching functionality
    initializeTheme();

    // Form validation
    setupFormValidation();

    // Initialize any other page-specific JS
    initializePageSpecificFeatures();
});

function toggleSidebar() {
    const sidebar = document.querySelector('.sidebar');
    sidebar.classList.toggle('collapsed');
    
    // Save state in localStorage
    localStorage.setItem('sidebarCollapsed', sidebar.classList.contains('collapsed'));
}

function initializeTheme() {
    // Set initial theme
    const savedTheme = localStorage.getItem('theme') || 'light';
    document.body.className = savedTheme + '-theme';
    
    // Set active theme button
    document.querySelectorAll('.theme-btn').forEach(btn => {
        if (btn.dataset.theme === savedTheme) {
            btn.classList.add('active');
        }
        
        btn.addEventListener('click', function() {
            const theme = this.dataset.theme;
            setTheme(theme);
        });
    });
}

function setTheme(theme) {
    document.body.className = theme + '-theme';
    localStorage.setItem('theme', theme);
    
    // Update active button state
    document.querySelectorAll('.theme-btn').forEach(btn => {
        btn.classList.remove('active');
        if (btn.dataset.theme === theme) {
            btn.classList.add('active');
        }
    });
}

function setupFormValidation() {
    document.querySelectorAll('form').forEach(form => {
        form.addEventListener('submit', function(e) {
            let isValid = true;
            const requiredFields = form.querySelectorAll('[required]');
            
            requiredFields.forEach(input => {
                if (!input.value.trim()) {
                    isValid = false;
                    markFieldAsInvalid(input);
                } else {
                    markFieldAsValid(input);
                }
            });
            
            if (!isValid) {
                e.preventDefault();
                showFormError('Please fill all required fields');
            }
        });
        
        // Add real-time validation
        form.querySelectorAll('[required]').forEach(input => {
            input.addEventListener('input', function() {
                if (this.value.trim()) {
                    markFieldAsValid(this);
                }
            });
        });
    });
}

function markFieldAsInvalid(input) {
    input.classList.add('invalid');
    input.classList.remove('valid');
    
    // Add error message if not exists
    if (!input.nextElementSibling || !input.nextElementSibling.classList.contains('error-message')) {
        const errorMsg = document.createElement('div');
        errorMsg.className = 'error-message';
        errorMsg.textContent = 'This field is required';
        input.insertAdjacentElement('afterend', errorMsg);
    }
}

function markFieldAsValid(input) {
    input.classList.add('valid');
    input.classList.remove('invalid');
    
    // Remove error message if exists
    if (input.nextElementSibling && input.nextElementSibling.classList.contains('error-message')) {
        input.nextElementSibling.remove();
    }
}

function showFormError(message) {
    // Create or update error notification
    let errorBox = document.querySelector('.form-error-notification');
    if (!errorBox) {
        errorBox = document.createElement('div');
        errorBox.className = 'form-error-notification';
        document.body.appendChild(errorBox);
    }
    
    errorBox.textContent = message;
    errorBox.style.display = 'block';
    
    // Hide after 5 seconds
    setTimeout(() => {
        errorBox.style.display = 'none';
    }, 5000);
}

function initializePageSpecificFeatures() {
    // Dashboard specific features
    if (document.querySelector('.dashboard-page')) {
        initializeDashboard();
    }
    
    // Student records specific features
    if (document.querySelector('.student-records-page')) {
        initializeStudentRecords();
    }
    
    // Settings specific features
    if (document.querySelector('.settings-page')) {
        initializeSettings();
    }
}

function initializeDashboard() {
    // Any dashboard-specific JS
    console.log('Initializing dashboard features');
}

function initializeStudentRecords() {
    // Add click handlers for verify buttons
    document.querySelectorAll('.btn-verify').forEach(btn => {
        btn.addEventListener('click', function(e) {
            if (!confirm('Are you sure you want to verify this student?')) {
                e.preventDefault();
            }
        });
    });
}

function initializeSettings() {
    // Settings page specific JS
    console.log('Initializing settings features');
}

// Utility function for making AJAX requests
function makeRequest(method, url, data, callback) {
    const xhr = new XMLHttpRequest();
    xhr.open(method, url);
    xhr.setRequestHeader('Content-Type', 'application/json');
    xhr.onload = function() {
        if (xhr.status >= 200 && xhr.status < 300) {
            callback(null, JSON.parse(xhr.responseText));
        } else {
            callback(new Error(xhr.statusText));
        }
    };
    xhr.onerror = function() {
        callback(new Error('Network error'));
    };
    xhr.send(JSON.stringify(data));
}