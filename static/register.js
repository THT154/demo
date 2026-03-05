const API_URL = 'http://localhost:8000';

document.getElementById('registerForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const username = document.getElementById('username').value;
    const email = document.getElementById('email').value;
    const fullname = document.getElementById('fullname').value;
    const password = document.getElementById('password').value;
    const errorDiv = document.getElementById('error-message');
    const successDiv = document.getElementById('success-message');
    
    errorDiv.classList.remove('show');
    successDiv.classList.remove('show');
    errorDiv.textContent = '';
    successDiv.textContent = '';
    
    try {
        const response = await fetch(`${API_URL}/register`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                username,
                email: email || null,
                fullname: fullname || null,
                password
            })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            successDiv.textContent = 'Đăng ký thành công! Chuyển đến trang đăng nhập...';
            successDiv.classList.add('show');
            
            setTimeout(() => {
                window.location.href = 'login.html';
            }, 2000);
        } else {
            errorDiv.textContent = data.detail || 'Đăng ký thất bại';
            errorDiv.classList.add('show');
        }
    } catch (error) {
        errorDiv.textContent = 'Lỗi kết nối đến server';
        errorDiv.classList.add('show');
    }
});
