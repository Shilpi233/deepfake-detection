// This is a pure JS file. Remove all HTML and CSS from here.
// Move HTML/CSS to your .html file and keep only JS code here.

// Login/Logout button logic
document.addEventListener('DOMContentLoaded', function() {
    var loginLink = document.getElementById('loginLink');
    var logoutLink = document.getElementById('logoutLink');
    if(loginLink && logoutLink) {
        if(localStorage.getItem('accessToken')) {
            loginLink.style.display = 'none';
            logoutLink.style.display = 'inline-block';
        } else {
            loginLink.style.display = 'inline-block';
            logoutLink.style.display = 'none';
        }
        logoutLink.onclick = function() {
            localStorage.removeItem('accessToken');
            localStorage.removeItem('refreshToken');
            localStorage.removeItem('authUser');
            window.location.href = 'login.html';
        };
    }

    // Upload form logic
    var uploadForm = document.getElementById('uploadForm');
    if (uploadForm) {
        uploadForm.addEventListener('submit', function(e) {
            e.preventDefault();
            const fileInput = document.getElementById('fileInput');
            const progress = document.getElementById('progress');
            const result = document.getElementById('result');
            result.textContent = '';
            if (!fileInput.files.length) {
                result.textContent = 'Please select a file.';
                return;
            }
            progress.classList.remove('hidden');
            // Simulate analysis (replace with real API call)
            setTimeout(() => {
                progress.classList.add('hidden');
                // Randomly simulate result for demo
                const isFake = Math.random() > 0.5;
                if (isFake) {
                    result.innerHTML = `<span style='color: red;'>This is a Fake!</span>`;
                } else {
                    result.innerHTML = `<span style='color: green;'>This is Real!</span>`;
                }
            }, 2000);
        });
    }
});
