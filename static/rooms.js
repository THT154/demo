const API_URL = 'http://localhost:8000';

function checkAuth() {
    const token = localStorage.getItem('access_token');
    if (!token) {
        window.location.href = 'login.html';
        return null;
    }
    return token;
}

function logout() {
    localStorage.removeItem('access_token');
    localStorage.removeItem('username');
    window.location.href = 'login.html';
}

async function loadRooms() {
    const token = checkAuth();
    if (!token) return;
    
    const container = document.getElementById('rooms-container');
    container.innerHTML = '<div class="loading">Đang tải danh sách phòng...</div>';
    
    try {
        const response = await fetch(`${API_URL}/rooms`, {
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });
        
        if (response.status === 401) {
            logout();
            return;
        }
        
        const rooms = await response.json();
        
        if (rooms.length === 0) {
            container.innerHTML = '<div class="loading">Không có phòng nào</div>';
            return;
        }
        
        container.innerHTML = rooms.map(room => `
            <div class="room-card">
                <div class="room-header">
                    <div class="room-code">${room.room_code}</div>
                    <span class="room-status ${room.status}">${room.status === 'active' ? 'Hoạt động' : 'Không hoạt động'}</span>
                </div>
                <div class="room-name">${room.room_name}</div>
                <div class="room-info"><strong>Sức chứa:</strong> ${room.capacity} người</div>
                <div class="room-info"><strong>Tòa nhà:</strong> ${room.building || 'N/A'}</div>
                <div class="room-info"><strong>Tầng:</strong> ${room.floor || 'N/A'}</div>
                ${room.equipment ? `<div class="room-info"><strong>Thiết bị:</strong> ${room.equipment}</div>` : ''}
                <button class="btn-book" onclick="bookRoom(${room.room_id})">Đặt phòng</button>
            </div>
        `).join('');
        
    } catch (error) {
        container.innerHTML = '<div class="error">Lỗi kết nối đến server</div>';
    }
}

function bookRoom(roomId) {
    alert(`Chức năng đặt phòng ${roomId} đang được phát triển`);
}

document.addEventListener('DOMContentLoaded', () => {
    const username = localStorage.getItem('username');
    if (username) {
        document.getElementById('username-display').textContent = `Xin chào, ${username}`;
    }
    
    document.getElementById('logoutBtn').addEventListener('click', logout);
    
    loadRooms();
});
