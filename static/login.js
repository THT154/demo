const API_URL = 'http://localhost:8000';

document.getElementById('loginForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;
    const errorDiv = document.getElementById('error-message');
    
    errorDiv.classList.remove('show');
    errorDiv.textContent = '';
    
    try {
        const formData = new URLSearchParams();
        formData.append('username', username);
        formData.append('password', password);
        
        const response = await fetch(`${API_URL}/login`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
            },
            body: formData
        });
        
        const data = await response.json();
        
        if (response.ok) {
            localStorage.setItem('access_token', data.access_token);
            localStorage.setItem('username', username);
            
            window.location.href = 'rooms.html';
        } else {
            errorDiv.textContent = data.detail || 'Đăng nhập thất bại';
            errorDiv.classList.add('show');
        }
    } catch (error) {
        errorDiv.textContent = 'Lỗi kết nối đến server';
        errorDiv.classList.add('show');
    }
});
