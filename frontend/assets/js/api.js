const API_URL = window.location.origin + "/api";

// Robust JWT decoding for Base64URL
function decodeJwt(token) {
    try {
        const base64Url = token.split('.')[1];
        let base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/');
        // Add padding
        while (base64.length % 4) {
            base64 += '=';
        }
        const jsonPayload = decodeURIComponent(atob(base64).split('').map(function(c) {
            return '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2);
        }).join(''));

        return JSON.parse(jsonPayload);
    } catch (e) {
        console.error("JWT Decode Error:", e);
        return null;
    }
}

async function apiFetch(endpoint, options = {}) {
    const token = localStorage.getItem('token');
    const headers = {
        'Content-Type': 'application/json',
        ...options.headers
    };

    if (token) {
        headers['Authorization'] = `Bearer ${token}`;
    }

    const config = {
        ...options,
        headers
    };

    try {
        const response = await fetch(`${API_URL}${endpoint}`, config);

        if (response.status === 401) {
            // Unauthorized, logout
            localStorage.removeItem('token');
            localStorage.removeItem('user');
            localStorage.removeItem('activePickupTimer');
            if (window.location.pathname !== '/index.html') {
                window.location.href = 'index.html';
            }
        }

        if (response.status === 403) {
            // Forbidden, redirect to dashboard if not admin
            const user = AuthService.getUser();
            if (user && user.role !== 'admin') {
                window.location.href = 'dashboard.html';
                return;
            }
        }

        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.detail || 'Something went wrong');
        }
        return data;
    } catch (error) {
        console.error('API Error:', error);
        throw error;
    }
}

// Authentication Service
const AuthService = {
    async login(username, password) {
        const params = new URLSearchParams();
        params.append('username', username);
        params.append('password', password);

        const response = await fetch(`${API_URL}/auth/login`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded'
            },
            body: params
        });

        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || 'Login failed');

        localStorage.setItem('token', data.access_token);

        const payload = decodeJwt(data.access_token);
        if (!payload) {
            throw new Error('Failed to parse authentication token. Please try again.');
        }

        localStorage.setItem('user', JSON.stringify({
            username: payload.sub,
            role: payload.role,
            full_name: payload.full_name || "",
            email: payload.email || ""
        }));

        return data;
    },

    async register(username, full_name, password, email, mobile_number) {
        return apiFetch('/auth/register', {
            method: 'POST',
            body: JSON.stringify({ username, full_name, password, email, mobile_number })
        });
    },

    logout() {
        localStorage.removeItem('token');
        localStorage.removeItem('user');
        localStorage.removeItem('activePickupTimer');
        window.location.href = 'index.html';
    },

    getUser() {
        const user = localStorage.getItem('user');
        return user ? JSON.parse(user) : null;
    }
};

// Toast notification utility
function showToast(title, message, duration = 5000) {
    let container = document.querySelector('.toast-container');
    if (!container) {
        container = document.createElement('div');
        container.className = 'toast-container';
        document.body.appendChild(container);
    }

    const icon = '✉';
    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.innerHTML = `
        <div class="toast-icon">${icon}</div>
        <div class="toast-body">
            <div class="toast-title">${title}</div>
            <div class="toast-message">${message}</div>
        </div>
        <button class="toast-close" onclick="this.closest('.toast').classList.add('toast-exit'); setTimeout(() => this.closest('.toast').remove(), 300)">&times;</button>
        <div class="toast-progress" style="animation-duration: ${duration}ms"></div>
    `;

    container.appendChild(toast);

    setTimeout(() => {
        if (toast.parentNode) {
            toast.classList.add('toast-exit');
            setTimeout(() => toast.remove(), 300);
        }
    }, duration);
}

// Resolve image URLs - converts relative backend paths to absolute URLs
function resolveImageUrl(url) {
    if (!url) return '';
    if (url.startsWith('http://') || url.startsWith('https://')) return url;
    // API_URL is "/api", so we just need the relative path from root
    // If url starts with /static, it's already root-relative
    return url;
}

// Ensure UTC strings are forced into local conversions correctly
function formatLocalDate(dateStr, returnObject = false) {
    if (!dateStr) return returnObject ? null : '';
    let d = dateStr;
    if (!d.includes('Z') && !d.includes('+')) d += 'Z';
    const dateObj = new Date(d);
    return returnObject ? dateObj : dateObj.toLocaleString();
}
