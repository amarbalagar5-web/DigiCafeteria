/* ==========================================
   Admin Panel JavaScript
   Extracted from admin.html <script> block
   ========================================== */

// Immediate role check before loading any data
(function() {
    const user = AuthService.getUser();
    if (!user || user.role !== 'admin') {
        window.location.href = 'index.html';
        return;
    }
})();

async function loadStats() {
    try {
        const stats = await apiFetch('/reports/stats');
        document.getElementById('stat-active').textContent = stats.active_orders;
        document.getElementById('stat-total').textContent = stats.total_orders;
        document.getElementById('stat-revenue').textContent = `₹${stats.total_revenue.toFixed(2)}`;
    } catch (err) { console.error(err); }
}

async function loadOrders() {
    try {
        const orders = await apiFetch('/orders/all');
        const tbody = document.getElementById('orders-table');
        if (orders.length === 0) {
            tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding: 2rem; color: var(--text-muted);">No orders found</td></tr>';
        } else {
            tbody.innerHTML = orders.map(order => `
                <tr>
                    <td style="font-weight: 900;">#${order.id}</td>
                    <td>
                        <div style="font-weight: 700;">${order.customer_name || order.customer_username}</div>
                        <div style="font-size: 0.7rem; color: var(--text-muted);">@${order.customer_username}</div>
                        <div style="font-size: 0.7rem; color: var(--text-muted);">${formatLocalDate(order.created_at)}</div>
                        ${order.pickup_time ? `<div style="font-size: 0.75rem; color: var(--dominos-blue); font-weight: 700; margin-top: 0.2rem;">Pickup: ${order.pickup_time}</div>` : ''}
                    </td>
                    <td style="font-size: 0.8rem; color: var(--text-muted);">
                         ${order.items.map(i => `${i.quantity}x #${i.menu_item_id}`).join(', ')}
                    </td>
                    <td>
                        <span class="badge" style="background: #eee; color: #333; border: 1px solid #ddd; font-size: 0.7rem;">
                            ${order.payment_method === 'razorpay' || order.payment_method === 'online' ? '📱 ONLINE' : '💵 CASH'}
                        </span>
                    </td>
                    <td id="timer-cell-${order.id}">
                        ${order.pickup_time && (order.status === 'pending' || order.status === 'preparing') ? `
                            <div class="admin-timer-badge" 
                                 data-admin-deadline="${getDeadline(order.created_at, order.pickup_time)}"
                                 data-order-id="${order.id}">
                                --:--
                            </div>
                            <div style="display: flex; gap: 0.3rem; margin-top: 0.3rem; justify-content: center;">
                                <button onclick="delayOrder(${order.id}, 2)" style="background: #f0fdfa; border:1px solid #5eead4; color: #0d9488; padding: 0.1rem 0.3rem; border-radius: 4px; font-size: 0.6rem; cursor: pointer; font-weight: 700;">+2m</button>
                                <button onclick="delayOrder(${order.id}, 5)" style="background: #f0fdfa; border:1px solid #5eead4; color: #0d9488; padding: 0.1rem 0.3rem; border-radius: 4px; font-size: 0.6rem; cursor: pointer; font-weight: 700;">+5m</button>
                            </div>
                        ` : (order.status === 'pending' || order.status === 'preparing') ? `
                            <div class="admin-timer-badge stopwatch" 
                                 data-start-time="${order.created_at}"
                                 style="background: #f0fdf4; color: #166534; border-color: #bbf7d0;">
                                --:--
                            </div>
                        ` : order.pickup_time ? `<span style="color:var(--text-muted); font-size:0.8rem; font-weight:700;">${order.pickup_time}</span>` : '<span style="color:#ccc;">-</span>'}
                    </td>
                    <td>
                        ${order.status === 'pending' || order.status === 'preparing' ? `
                            <button class="btn-primary" 
                                    style="padding: 0.4rem 1rem; font-size: 0.75rem; width: 100%;"
                                    onclick="updateStatus(${order.id}, 'completed')">
                                READY
                            </button>
                        ` : order.status === 'completed' ? `
                            <button class="btn-success" 
                                    style="padding: 0.4rem 1rem; font-size: 0.75rem; width: 100%; background: #10b981; color: white; border: none; border-radius: 4px; cursor: pointer; font-weight: 700; text-transform: uppercase;"
                                    onclick="updateStatus(${order.id}, 'delivered')">
                                PICKED UP
                            </button>
                        ` : order.status === 'cancelled' ? `
                            ${order.refund_amount > 0 ? `
                                <span class="badge" style="background: #eef2ff; color: #4f46e5; width: 100%; display: block; text-align: center; border: 1px solid #4f46e5;">
                                    REFUNDED ₹${order.refund_amount.toFixed(2)}<br>
                                    <small style="font-size: 0.6rem;">${order.refund_type ? order.refund_type.replace('_', ' ').toUpperCase() : 'AUTOMATIC'}</small>
                                </span>
                            ` : `
                                <button class="btn-outline" 
                                        style="padding: 0.4rem 1rem; font-size: 0.75rem; border-color: var(--dominos-red); color: var(--dominos-red); width: 100%;"
                                        onclick="processRefund(${order.id}, 'overtime_cancellation')">
                                    PROCESS LATE REFUND (50%)
                                </button>
                            `}
                        ` : `
                            <span class="badge badge-${order.status}" style="width: 100%; display: block; text-align: center;">
                                ${order.status.toUpperCase()}
                            </span>
                        `}
                    </td>
                </tr>
            `).join('');
        }
    } catch (err) { 
        console.error(err); 
        // Show a small error in the table instead of a disruptive alert
        document.getElementById('orders-table').innerHTML = `<tr><td colspan="6" style="text-align:center; color: var(--dominos-red); padding: 2rem;">Failed to sync live orders: ${err.message}</td></tr>`;
    }
}

async function updateStatus(id, status) {
    try {
        await apiFetch(`/orders/${id}/status?status=${status}`, { method: 'PATCH' });
        loadOrders();
        loadStats();
    } catch (err) { alert(err.message); }
}

async function processRefund(id, refundType) {
    const refundText = refundType === 'overtime_cancellation' ? '50% refund for late arrival cancellation' : '50% refund for order cancellation';
    if (!confirm(`Are you sure you want to process a ${refundText} for this cancelled order?`)) return;
    try {
        await apiFetch(`/orders/${id}/refund?refund_type=${refundType}`, { method: 'POST' });
        loadOrders();
    } catch (err) { alert(err.message); }
}

async function loadMenu() {
    try {
        const menu = await apiFetch('/menu/all');
        const tbody = document.getElementById('menu-table');
        tbody.innerHTML = menu.map(item => `
            <tr>
                <td style="font-weight: 700;">#${item.id}</td>
                <td>
                    <img src="${resolveImageUrl(item.image_url) || 'https://images.unsplash.com/photo-1513104890138-7c749659a591?q=80&w=100'}" 
                         style="width: 40px; height: 40px; object-fit: cover; border-radius: 4px; border: 1px solid #ddd;">
                </td>
                <td style="font-weight: 700;">${item.name}</td>
                <td><span class="badge badge-success" style="background: var(--dominos-blue);">${item.category}</span></td>
                <td style="font-weight: 900;">₹${item.price.toFixed(2)}</td>
                <td style="color: var(--text-muted);">₹${item.cost_price.toFixed(2)}</td>
                <td><span class="badge ${item.is_available ? 'badge-success' : 'badge-danger'}">${item.is_available ? 'Active' : 'Stock Out'}</span></td>
                <td>
                    <button class="btn-outline" style="padding: 0.3rem 0.6rem; font-size: 0.7rem;" onclick="editMenuItem(${JSON.stringify(item).replace(/"/g, '&quot;')})">Edit</button>
                    <button class="btn-outline" style="padding: 0.3rem 0.6rem; font-size: 0.7rem; color: ${item.is_available ? 'var(--dominos-blue)' : 'var(--success)'}; border-color: ${item.is_available ? 'var(--dominos-blue)' : 'var(--success)'};" 
                            onclick='toggleStock(${JSON.stringify(item).replace(/"/g, "&quot;")})'>
                        ${item.is_available ? 'Stock Out' : 'Stock In'}
                    </button>
                    <button class="btn-outline" style="padding: 0.3rem 0.6rem; font-size: 0.7rem; color: var(--dominos-red); border-color: var(--dominos-red);" onclick="deleteItem(${item.id})">Delete</button>
                </td>
            </tr>
        `).join('');
    } catch (err) { console.error(err); }
}

async function toggleStock(item) {
    try {
        // Flip the is_available status
        const updatedItem = {
            ...item,
            is_available: !item.is_available
        };

        await apiFetch(`/menu/${item.id}`, {
            method: 'PUT',
            body: JSON.stringify(updatedItem)
        });

        loadMenu(); // Refresh the table
    } catch (err) { alert(err.message); }
}

async function loadDailyReport() {
    try {
        const report = await apiFetch('/reports/daily');
        document.getElementById('report-content').innerHTML = `
            <div style="font-weight: 900; color: var(--success);">₹${report.total_sales.toFixed(2)} VOL</div>
            <div style="margin: 0.5rem 0;">${report.total_orders} TICKETS</div>
            <div style="font-weight: 900; color: var(--dominos-blue);">PROFIT ₹${report.profit.toFixed(2)}</div>
        `;
    } catch (err) { console.error(err); }
}

async function loadMonthlyReport() {
    try {
        const report = await apiFetch('/reports/monthly');
        document.getElementById('monthly-report-content').innerHTML = `
            <div style="font-weight: 900; color: var(--success);">₹${report.total_sales.toFixed(2)} VOL</div>
            <div style="margin: 0.5rem 0;">MTH ${report.month}</div>
            <div style="font-weight: 900; color: var(--dominos-blue);">PROFIT ₹${report.profit.toFixed(2)}</div>
        `;
    } catch (err) { console.error(err); }
}

async function loadWeeklyReport() {
    try {
        const report = await apiFetch('/reports/weekly');
        document.getElementById('weekly-report-content').innerHTML = `
            <div style="font-weight: 900; color: var(--success);">₹${report.total_sales.toFixed(2)} VOL</div>
            <div style="margin: 0.5rem 0;">${report.week_range}</div>
            <div style="font-weight: 900; color: var(--dominos-blue);">PROFIT ₹${report.profit.toFixed(2)}</div>
        `;
    } catch (err) { console.error(err); }
}

async function loadItemPerformance() {
    const dateInput = document.getElementById('perfo-date');
    const selectedDate = dateInput.value;
    const tbody = document.getElementById('performance-table');
    
    try {
        const data = await apiFetch(`/reports/item-performance${selectedDate ? '?date=' + selectedDate : ''}`);
        
        if (data.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" style="text-align:center; padding: 2rem; color: var(--text-muted);">No items found in menu</td></tr>';
            return;
        }

        // Identify best and low performing items
        let best = data[0];
        let low = data[0];
        
        data.forEach(item => {
            if (item.revenue > best.revenue) best = item;
            if (item.orders_count < low.orders_count) low = item;
        });

        let totalDayRevenue = 0;
        let totalDayProfit = 0;

        const rows = data.sort((a, b) => b.revenue - a.revenue).map(item => {
            totalDayRevenue += item.revenue;
            totalDayProfit += item.total_profit;
            
            let marker = '';
            if (item.revenue > 0 && item.id === best.id) marker = ' 🔥';
            if (item.id === low.id && item.orders_count < 3) marker = ' ⚠️';

            return `
                <tr>
                    <td style="font-weight: 700;">${item.name}${marker}</td>
                    <td style="font-weight: 700;">${item.orders_count}</td>
                    <td style="font-weight: 900;">₹${item.revenue.toFixed(2)}</td>
                    <td style="color: var(--text-muted);">₹${item.cost_price.toFixed(2)}</td>
                    <td style="font-weight: 700; color: var(--dominos-blue);">₹${item.total_profit.toFixed(2)}</td>
                </tr>
            `;
        }).join('');

        tbody.innerHTML = rows + `
            <tr style="background: #f8fafc; font-weight: 900; border-top: 2px solid #eee;">
                <td colspan="2" style="text-align: right; padding: 1rem;">TOTALS:</td>
                <td style="color: var(--success); padding: 1rem;">₹${totalDayRevenue.toFixed(2)}</td>
                <td style="padding: 1rem;">-</td>
                <td style="color: var(--dominos-blue); padding: 1rem;">₹${totalDayProfit.toFixed(2)}</td>
            </tr>
        `;
    } catch (err) { 
        console.error(err); 
        tbody.innerHTML = `<tr><td colspan="5" style="text-align:center; color: var(--dominos-red); padding: 2rem;">Failed to load performance data: ${err.message}</td></tr>`;
    }
}

async function loadOrderLogs() {
    const dateInput = document.getElementById('logs-date');
    const selectedDate = dateInput ? dateInput.value : '';
    const tbody = document.getElementById('logs-table');
    try {
        const url = `/reports/order-logs${selectedDate ? '?date=' + selectedDate : ''}`;
        const logs = await apiFetch(url);
        if (logs.length === 0) {
            tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding: 2rem; color: var(--text-muted);">No order logs found</td></tr>';
            return;
        }
        tbody.innerHTML = logs.map(log => `
            <tr>
                <td style="font-weight: 900;">#${log.id}</td>
                <td>
                    <div style="font-weight: 700;">${log.customer_name}</div>
                    <div style="font-size: 0.7rem; color: var(--text-muted);">@${log.customer_username}</div>
                </td>
                <td style="font-size: 0.8rem;">${log.items}</td>
                <td style="font-weight: 700;">₹${log.total_amount.toFixed(2)}</td>
                <td style="font-size: 0.8rem; color: var(--text-muted);">${formatLocalDate(log.created_at)}</td>
                <td><span class="badge badge-${log.status}" style="font-size: 0.65rem;">${log.status.toUpperCase()}</span></td>
            </tr>
        `).join('');
    } catch (err) {
        console.error(err);
        tbody.innerHTML = `<tr><td colspan="6" style="text-align:center; color: var(--dominos-red);">Error: ${err.message}</td></tr>`;
    }
}

async function loadCustomerAnalysis() {
    const tbody = document.getElementById('analysis-table');
    try {
        const analysis = await apiFetch('/reports/customer-analysis');
        if (analysis.length === 0) {
            tbody.innerHTML = '<tr><td colspan="4" style="text-align:center; padding: 2rem; color: var(--text-muted);">No customer data found</td></tr>';
            return;
        }
        tbody.innerHTML = analysis.map(cust => `
            <tr>
                <td style="font-weight: 700;">${cust.full_name}</td>
                <td>@${cust.username}</td>
                <td style="font-weight: 700;">${cust.total_orders}</td>
                <td style="font-weight: 900; color: var(--success);">₹${cust.total_spent.toFixed(2)}</td>
            </tr>
        `).join('');
    } catch (err) {
        console.error(err);
        tbody.innerHTML = `<tr><td colspan="4" style="text-align:center; color: var(--dominos-red);">Error: ${err.message}</td></tr>`;
    }
}

function showPane(pane, link) {
    document.querySelectorAll('.pane').forEach(p => p.style.display = 'none');
    document.getElementById(`${pane}-pane`).style.display = 'block';
    document.querySelectorAll('.manage-link').forEach(l => l.classList.remove('active'));
    link.classList.add('active');
    if (pane === 'orders') { loadStats(); loadOrders(); }
    if (pane === 'menu') loadMenu();
    if (pane === 'reports') { 
        loadDailyReport(); 
        loadWeeklyReport();
        loadMonthlyReport(); 
        loadItemPerformance();
        loadOrderLogs();
        loadCustomerAnalysis();
    }
    if (pane === 'feedback') loadFeedback();
}

function openMenuModal() {
    document.getElementById('modal-title').textContent = 'Item Configuration';
    document.getElementById('menu-form').reset();
    document.getElementById('item-id').value = '';
    document.getElementById('image-preview').style.display = 'none';
    document.getElementById('preview-placeholder').style.display = 'block';
    document.getElementById('menu-modal').style.display = 'flex';
}

async function loadFeedback() {
    try {
        const list = await apiFetch('/feedback/all');
        const tbody = document.getElementById('feedback-table');
        if (!list || list.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" style="text-align:center; color:var(--text-muted);">No feedback available</td></tr>';
            return;
        }
        tbody.innerHTML = list.map(f => `
            <tr>
                <td style="font-weight:700;">${f.order_id ? '#' + f.order_id : '-'}</td>
                <td>
                    <div style="font-weight:700;">${f.customer_name || ''}</div>
                    <div style="font-size:0.7rem; color:var(--text-muted);">@${f.customer_username || ''}</div>
                </td>
                <td style="font-weight:900; color:var(--dominos-blue);">${'★'.repeat(Number(f.rating) || 0)}${'☆'.repeat(5 - (Number(f.rating) || 0))}</td>
                <td style="color:var(--text-main);">${f.review || ''}</td>
                <td style="font-size:0.8rem; color:var(--text-muted);">${formatLocalDate(f.created_at)}</td>
            </tr>
        `).join('');
    } catch (err) { console.error(err); }
}

function closeMenuModal() {
    document.getElementById('menu-modal').style.display = 'none';
}

function editMenuItem(item) {
    document.getElementById('modal-title').textContent = 'Modify Configuration';
    document.getElementById('item-id').value = item.id;
    document.getElementById('item-name').value = item.name;
    document.getElementById('item-category').value = item.category;
    document.getElementById('item-price').value = item.price;
    document.getElementById('item-cost').value = item.cost_price;
    document.getElementById('item-available').checked = item.is_available;
    document.getElementById('item-description').value = item.description || '';
    document.getElementById('item-image-url').value = item.image_url || '';
    document.getElementById('item-image-file').value = ''; // Reset file input
    
    const preview = document.getElementById('image-preview');
    const placeholder = document.getElementById('preview-placeholder');
    if (item.image_url) {
        preview.src = resolveImageUrl(item.image_url);
        preview.style.display = 'block';
        placeholder.style.display = 'none';
    } else {
        preview.style.display = 'none';
        placeholder.style.display = 'block';
    }
    document.getElementById('menu-modal').style.display = 'flex';
}

// Preview image logic
document.getElementById('item-image-file').onchange = function(e) {
    const file = e.target.files[0];
    if (file) {
        const reader = new FileReader();
        reader.onload = function(event) {
            const preview = document.getElementById('image-preview');
            const placeholder = document.getElementById('preview-placeholder');
            preview.src = event.target.result;
            preview.style.display = 'block';
            placeholder.style.display = 'none';
        };
        reader.readAsDataURL(file);
    }
};

document.getElementById('menu-form').onsubmit = async (e) => {
    e.preventDefault();
    const id = document.getElementById('item-id').value;
    const fileInput = document.getElementById('item-image-file');
    let imageUrl = document.getElementById('item-image-url').value;

    try {
        // If a new file is selected, upload it first
        if (fileInput.files.length > 0) {
            const formData = new FormData();
            formData.append('file', fileInput.files[0]);
            
            const uploadResult = await fetch(`${API_URL}/menu/upload`, {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${localStorage.getItem('token')}`
                },
                body: formData
            });
            
            if (!uploadResult.ok) {
                const errData = await uploadResult.json();
                throw new Error(errData.detail || 'Image upload failed');
            }
            
            const uploadData = await uploadResult.json();
            imageUrl = uploadData.url;
        }

        const data = {
            name: document.getElementById('item-name').value.toUpperCase().trim(),
            category: document.getElementById('item-category').value.toUpperCase().trim(),
            price: parseFloat(document.getElementById('item-price').value),
            cost_price: parseFloat(document.getElementById('item-cost').value),
            is_available: document.getElementById('item-available').checked,
            description: document.getElementById('item-description').value,
            image_url: imageUrl
        };

        if (id) {
            await apiFetch(`/menu/${id}`, { method: 'PUT', body: JSON.stringify(data) });
        } else {
            await apiFetch(`/menu/`, { method: 'POST', body: JSON.stringify(data) });
        }
        closeMenuModal();
        loadMenu();
    } catch (err) { 
        alert(err.message); 
    }
};

async function deleteItem(id) {
    if (!confirm('DESTRUCTIVE ACTION: Drop item from library?')) return;
    try {
        await apiFetch(`/menu/${id}`, { method: 'DELETE' });
        loadMenu();
    } catch (err) { alert(err.message); }
}

document.getElementById('logout-btn').onclick = () => {
    AuthService.logout();
    window.location.href = 'index.html';
};

// Initial load
loadStats();
loadOrders();

// Initialize Analytics Date Picker
(function() {
    const dateInput = document.getElementById('perfo-date');
    if (dateInput) {
        const today = new Date().toISOString().split('T')[0];
        dateInput.value = today;
        dateInput.max = today;
        
        const threeMonthsAgo = new Date();
        threeMonthsAgo.setMonth(threeMonthsAgo.getMonth() - 3);
        dateInput.min = threeMonthsAgo.toISOString().split('T')[0];
    }

    const logsDateInput = document.getElementById('logs-date');
    if (logsDateInput) {
        const today = new Date().toISOString().split('T')[0];
        logsDateInput.value = today;
        logsDateInput.max = today;
    }
})();

// Polling
setInterval(() => {
    const activePane = document.querySelector('.manage-link.active').textContent.toLowerCase();
    if (activePane.includes('orders')) {
        loadStats();
        loadOrders();
    }
}, 15000);

// helper to calculate deadline
function getDeadline(createdAt, pickupTime) {
    const match = pickupTime.match(/(\d+)/);
    const minutes = match ? parseInt(match[1]) : 0;
    return formatLocalDate(createdAt, true).getTime() + (minutes * 60000);
}

function getElapsed(createdAt) {
    const start = formatLocalDate(createdAt, true).getTime();
    const now = Date.now();
    const diff = now - start;
    const mins = Math.floor(diff / 60000);
    const secs = Math.floor((diff % 60000) / 1000);
    return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
}

// Live Admin Countdown
setInterval(() => {
    document.querySelectorAll('[data-admin-deadline]').forEach(el => {
        const deadline = parseInt(el.dataset.adminDeadline);
        const now = Date.now();
        const diff = deadline - now;

        if (diff <= 0) {
            el.textContent = "00:00";
            el.classList.add('overdue');
            el.classList.remove('urgent');
            
            // Trigger Auto-Cancellation if not already handled
            const orderId = el.dataset.orderId;
            if (orderId && !el.dataset.handled) {
                el.dataset.handled = "true";
                handleAdminOvertimeCancel(orderId);
            }
            return;
        }

        const mins = Math.floor(diff / 60000);
        const secs = Math.floor((diff % 60000) / 1000);
        el.textContent = `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;

        if (diff < 60000) {
            el.classList.add('urgent');
        } else {
            el.classList.remove('urgent', 'overdue');
        }
    });

    // Live Admin Stopwatch
    document.querySelectorAll('[data-start-time]').forEach(el => {
        el.textContent = getElapsed(el.dataset.startTime);
    });
}, 1000);

async function handleAdminOvertimeCancel(orderId) {
    try {
        // Call the overtime-cancel endpoint (now allowed for admins)
        await apiFetch(`/orders/${orderId}/overtime-cancel`, { method: 'POST' });
        
        // Refresh to show updated status and refund
        loadOrders();
        loadStats();
        
        console.log(`Order #${orderId} auto-cancelled due to overtime.`);
    } catch (err) {
        console.error(`Failed to auto-cancel order #${orderId}:`, err);
    }
}

async function delayOrder(orderId, mins) {
    try {
        await apiFetch(`/orders/${orderId}/delay?minutes=${mins}`, { method: 'POST' });
        if (typeof loadOrders === 'function') loadOrders();
    } catch (err) {
        alert('Delay failed: ' + err.message);
    }
}
