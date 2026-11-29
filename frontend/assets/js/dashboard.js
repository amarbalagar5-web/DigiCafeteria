/* ==========================================
   Dashboard Page JavaScript
   Extracted from dashboard.html <script> blocks
   ========================================== */

let fullMenu = [];
let cart = [];

async function loadMenu() {
    try {
        fullMenu = await apiFetch('/menu/');
        renderCategories();
        renderMenu(fullMenu);
    } catch (err) { console.error(err); }
}

function renderCategories() {
    const categories = ['All', ...new Set(fullMenu.map(item => item.category))];
    const list = document.getElementById('category-list');
    list.innerHTML = categories.map(cat => `
        <button class="category-btn ${cat === 'All' ? 'active' : ''}" onclick="filterMenu('${cat}', this)">${cat}</button>
    `).join('');
}

function filterMenu(cat, btn) {
    document.querySelectorAll('.category-btn').forEach(b => b.classList.remove('active'));
    if (btn) btn.classList.add('active');

    const filtered = cat === 'All' ? fullMenu : fullMenu.filter(item => item.category === cat);
    renderMenu(filtered);
}

function renderMenu(items) {
    const container = document.getElementById('menu-container');
    container.innerHTML = items.map(item => `
        <div class="card menu-card fade-in">
            <img src="${resolveImageUrl(item.image_url) || 'https://images.unsplash.com/photo-1546069901-ba9599a7e63c?q=80&w=500'}" 
                 style="width: 100%; height: 180px; object-fit: cover; border-bottom: 2px solid #eee;">
            <div class="menu-card-body">
                <div class="badge badge-success" style="margin-bottom: 0.5rem; display: inline-block;">${item.category}</div>
                <h3 style="color: var(--text-main); font-size: 1.25rem;">${item.name}</h3>
                <p style="color: var(--text-muted); font-size: 0.85rem; margin-top: 0.5rem;">${item.description || 'Deliciously crafted for your taste.'}</p>
                <div class="menu-card-price" style="margin-top: 1rem; color: var(--dominos-red); font-size: 1.4rem;">₹${item.price.toFixed(2)}</div>
                <button class="btn-outline" style="width: 100%; margin-top: 1rem; border-color: var(--dominos-red); color: var(--dominos-red);" onclick="addToCart(${item.id})">Add to Order</button>
            </div>
        </div>
    `).join('');
}

function addToCart(id) {
    const item = fullMenu.find(i => i.id === id);
    const inCart = cart.find(c => c.id === id);
    if (inCart) {
        inCart.quantity++;
    } else {
        cart.push({ ...item, quantity: 1 });
    }
    updateCartUI();
}

function updateCartUI() {
    const container = document.getElementById('cart-container');
    const totalQuantity = cart.reduce((sum, item) => sum + item.quantity, 0);
    document.getElementById('cart-badge').textContent = totalQuantity;

    if (cart.length === 0) {
        container.innerHTML = '<p style="text-align: center; color: var(--text-muted); margin-top: 2rem;">Your cart is empty.</p>';
        document.getElementById('cart-total').textContent = '₹0.00';
        return;
    }

    container.innerHTML = cart.map(item => `
        <div class="cart-item">
            <div>
                <div style="font-weight: 700;">${item.name}</div>
                <div style="color: var(--text-muted); font-size: 0.8rem;">₹${item.price.toFixed(2)} x ${item.quantity}</div>
            </div>
            <div style="display: flex; align-items: center; gap: 0.5rem;">
                <button onclick="changeQty(${item.id}, -1)" style="padding: 0.2rem 0.5rem; background: #eee; color: #333;">-</button>
                <span>${item.quantity}</span>
                <button onclick="changeQty(${item.id}, 1)" style="padding: 0.2rem 0.5rem; background: #eee; color: #333;">+</button>
            </div>
        </div>
    `).join('');

    const total = cart.reduce((sum, item) => sum + (item.price * item.quantity), 0);
    document.getElementById('cart-total').textContent = `₹${total.toFixed(2)}`;

    // Show selected pickup timing if exists
    const pickupTime = sessionStorage.getItem('checkoutPickupTime');
    const deadline = sessionStorage.getItem('checkoutPickupDeadline');
    
    if (pickupTime && pickupTime !== 'null') {
        const timingDiv = document.createElement('div');
        timingDiv.style.cssText = 'margin-top: 1rem; padding: 0.8rem; background: #eef2ff; border-radius: 8px; border: 1px solid #e0e7ff; display: flex; align-items: center; gap: 0.8rem;';
        
        const countdownHtml = deadline ? `<div style="font-size: 0.9rem; font-weight: 800; color: #4338ca;" data-deadline="${deadline}">Calculating...</div>` : '';
        
        timingDiv.innerHTML = `
            <span style="font-size: 1.2rem;">🕒</span>
            <div style="flex-grow: 1;">
                <div style="font-size: 0.75rem; color: #4338ca; font-weight: 700; text-transform: uppercase;">Selected Pickup</div>
                <div style="font-weight: 800; color: #1e1b4b; display: flex; justify-content: space-between; align-items: center;">
                    <span>${pickupTime}</span>
                    ${countdownHtml}
                </div>
            </div>
            <button onclick="sessionStorage.removeItem('checkoutPickupTime'); sessionStorage.removeItem('checkoutPickupDeadline'); updateCartUI();" style="color: #94a3b8; background: none; border: none; font-size: 1.2rem; cursor: pointer;">×</button>
        `;
        container.appendChild(timingDiv);
    }
}

function changeQty(id, delta) {
    const item = cart.find(c => c.id === id);
    item.quantity += delta;
    if (item.quantity <= 0) {
        cart = cart.filter(c => c.id !== id);
    }
    updateCartUI();
}

let selectedPickupTime = null;

async function placeOrder() {
    if (cart.length === 0) return alert('Cart is empty!');
    selectedPickupTime = null; // Reset
    document.getElementById('pickup-modal').style.display = 'flex';
}

function closePickupModal() {
    document.getElementById('pickup-modal').style.display = 'none';
}

function skipPickupTime() {
    selectedPickupTime = null;
    closePickupModal();
    goToPaymentPage();
}

function selectPickupTime(minutes) {
    selectedPickupTime = `${minutes} Mins`;
    const deadline = new Date().getTime() + (minutes * 60 * 1000);
    sessionStorage.setItem('checkoutPickupDeadline', deadline);
    closePickupModal();
    
    // Show confirmation popup with only duration
    const confirmModal = document.getElementById('pickup-confirm-modal');
    document.getElementById('pickup-confirm-message').innerHTML = `Selected: <strong>${minutes} Mins</strong>`;
    confirmModal.style.display = 'flex';

    // Auto-close after 1.5s (faster since it's simpler) and open payment
    setTimeout(() => {
        confirmModal.style.display = 'none';
        goToPaymentPage();
    }, 1500);
}

function goToPaymentPage() {
    sessionStorage.setItem('checkoutCart', JSON.stringify(cart));
    sessionStorage.setItem('checkoutPickupTime', selectedPickupTime);
    window.location.href = 'payment.html';
}

/* Payment logic moved to payment.html */

async function showBill(orderId) {
    try {
        const order = await apiFetch(`/orders/${orderId}`);
        renderBill(order);
        document.getElementById('bill-modal').style.display = 'block';
    } catch (err) {
        alert('Error loading bill: ' + err.message);
    }
}

let currentBillOrder = null;

function renderBill(order) {
    currentBillOrder = order;
    const container = document.getElementById('bill-content');
    const date = formatLocalDate(order.created_at);
    
    container.innerHTML = `
        <div class="bill-header">
            <h1>DIGICAFE</h1>
            <p>Digital Cafeteria System</p>
            <p>Receipt #${order.id}</p>
        </div>
        
        <div class="bill-info">
            <div>
                <strong>Customer:</strong> ${order.customer_name || order.customer_username}<br>
                <strong>Date:</strong> ${date}<br>
                ${order.pickup_time ? `<strong>Pickup Time:</strong> ${order.pickup_time} ${getAbsolutePickupTime(order.pickup_time, order.created_at)}` : ''}
            </div>
            <div style="text-align: right;">
                ${order.status === 'cancelled' ? `
                    <div style="color: var(--dominos-red); font-weight: 800; margin-bottom: 0.2rem;">ORDER CANCELLED</div>
                    <strong>Refund:</strong> ₹${(order.total_amount * 0.5).toFixed(2)}
                ` : `
                    <strong>Payment:</strong> ${order.payment_method.toUpperCase()}<br>
                    <strong>Status:</strong> ${order.status.toUpperCase()}
                `}
            </div>
        </div>
        
        <table class="bill-table">
            <thead>
                <tr>
                    <th>Item</th>
                    <th>Qty</th>
                    <th style="text-align: right;">Price</th>
                    <th style="text-align: right;">Total</th>
                </tr>
            </thead>
            <tbody>
                ${order.items.map(item => `
                    <tr>
                        <td>${item.menu_item_name}</td>
                        <td>${item.quantity}</td>
                        <td style="text-align: right;">₹${item.price_at_order.toFixed(2)}</td>
                        <td style="text-align: right;">₹${(item.price_at_order * item.quantity).toFixed(2)}</td>
                    </tr>
                `).join('')}
            </tbody>
        </table>
        
        <div class="bill-total">
            Grand Total: ₹${order.total_amount.toFixed(2)}
        </div>

        <div style="margin-top: 1.5rem; background: #fffbeb; border: 1px dashed #f59e0b; padding: 1rem; border-radius: 4px; font-family: 'Inter', sans-serif;">
            <p style="color: #b45309; font-size: 0.8rem; font-weight: 700; margin: 0 0 0.3rem 0;">⚠️ Important Note:</p>
            <p style="color: #92400e; font-size: 0.75rem; margin: 0;">If your order is cancelled due to late arrival, the paid amount will be cut, and the refund will be processed directly to your account.</p>
        </div>
        
        <div class="bill-footer">
            <p>Thank you for dining with us!</p>
            <p>Visit again soon.</p>
        </div>
    `;
}

function downloadBill() {
    if (!currentBillOrder) return;
    const element = document.getElementById('bill-content');
    const opt = {
        margin: 1,
        filename: `Receipt-#${currentBillOrder.id}.pdf`,
        image: { type: 'jpeg', quality: 0.98 },
        html2canvas: { scale: 2 },
        jsPDF: { unit: 'in', format: 'letter', orientation: 'portrait' }
    };
    html2pdf().set(opt).from(element).save();
}

function closeBillModal() {
    document.getElementById('bill-modal').style.display = 'none';
}

async function loadHistory() {
    try {
        const orders = await apiFetch('/orders/my');
        const container = document.getElementById('history-container');

        if (orders.length === 0) {
            container.innerHTML = '<div style="text-align: center; padding: 5rem 2rem; color: var(--text-muted);"><div style="font-size: 4rem; margin-bottom: 1rem;">🍽️</div><h3>No orders yet</h3><p>Your delicious journey hasn\'t started. Order something amazing today!</p><button class="btn-secondary" style="margin-top: 2rem;" onclick="toggleHistory()">Go to Menu</button></div>';
            return;
        }

        // Group by date
        const groups = {};
        orders.forEach(order => {
            const dateStr = formatLocalDate(order.created_at, true).toLocaleDateString('en-US', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' });
            if (!groups[dateStr]) groups[dateStr] = [];
            groups[dateStr].push(order);
        });

        container.innerHTML = Object.keys(groups).map(dateStr => `
            <div class="history-date-group">
                <div class="history-date-label">${dateStr}</div>
                <div class="history-cards-container">
                ${groups[dateStr].map(order => {
                    const isCancelled = order.status === 'cancelled';
                    const isDelivered = order.status === 'delivered';
                    const isPending = order.status === 'pending';

                    return `
                        <div class="mealpe-order-card fade-in">
                            <div class="mealpe-section">
                                <div style="display: flex; align-items: center; gap: 1rem;">
                                    <div style="width: 48px; height: 48px; background: #eef2ff; border-radius: 12px; display: flex; align-items: center; justify-content: center; color: #4f46e5; font-size: 1.2rem;">
                                        #${order.id}
                                    </div>
                                    <div>
                                        <div style="font-weight: 900; color: #111827; font-size: 1.1rem;">DigiCafe</div>
                                        <div style="font-size: 0.85rem; color: #6b7280;">Dine-in / Pickup</div>
                                    </div>
                                </div>
                            </div>
                            
                            <div class="mealpe-section">
                                <div class="mealpe-tracker">
                                    <div class="mealpe-tracker-step">
                                        <div class="mealpe-icon blue-check">✓</div>
                                        <div class="mealpe-step-content">
                                            <div class="title">Order Placed</div>
                                            <div class="subtitle">Waiting for the restaurant to update order</div>
                                        </div>
                                    </div>
                                    <div class="mealpe-line ${isCancelled ? 'red-line' : (isDelivered ? 'blue-line' : 'gray-line')}"></div>
                                    
                                    ${isCancelled ? `
                                    <div class="mealpe-tracker-step">
                                        <div class="mealpe-icon red-check">✗</div>
                                        <div class="mealpe-step-content">
                                            <div class="title" style="color: #ef4444;">Order Cancelled</div>
                                            <div class="subtitle">Your order has been cancelled</div>
                                        </div>
                                    </div>
                                    ` : isDelivered ? `
                                    <div class="mealpe-tracker-step">
                                        <div class="mealpe-icon green-check">✓</div>
                                        <div class="mealpe-step-content">
                                            <div class="title" style="color: #10b981;">Order Delivered</div>
                                            <div class="subtitle">Enjoy your meal!</div>
                                        </div>
                                    </div>
                                    ` : `
                                    <div class="mealpe-tracker-step">
                                        <div class="mealpe-icon-dot ${isPending ? 'gray-dot' : 'blue-dot'}"></div>
                                        <div class="mealpe-step-content">
                                            <div class="title" style="color: ${isPending ? '#9ca3af' : '#4f46e5'};">${order.status.toUpperCase()}</div>
                                            <div class="subtitle">Order is currently ${order.status}</div>
                                        </div>
                                    </div>
                                    `}
                                </div>
                            </div>

                            <div class="mealpe-section" style="display: flex; justify-content: space-between; align-items: center; background: #fafafa;">
                                <div>
                                    <div style="font-size: 0.8rem; color: #6b7280; margin-bottom: 0.3rem;">Order/Payment Type</div>
                                    <div style="font-size: 0.95rem; font-weight: 700; color: #111827;">${order.payment_method.toUpperCase()}</div>
                                </div>
                                ${order.pickup_time ? `
                                <div style="text-align: center;">
                                    <div style="font-size: 0.8rem; color: #6b7280; margin-bottom: 0.3rem;">Pickup Time</div>
                                    <div style="font-size: 0.95rem; font-weight: 700; color: #111827;">${order.pickup_time}</div>
                                </div>
                                ` : ''}
                                <div style="text-align: right;">
                                    <div style="font-size: 0.8rem; color: #6b7280; margin-bottom: 0.3rem;">Schedule Time</div>
                                    <div style="font-size: 0.95rem; font-weight: 700; color: #111827;">${(() => {
                                        return formatLocalDate(order.created_at, true).toLocaleString('en-US', { month: 'short', day: 'numeric', year: 'numeric', hour: 'numeric', minute: '2-digit' });
                                    })()}</div>
                                </div>
                            </div>

                            <div class="mealpe-section">
                                <div style="font-size: 0.8rem; font-weight: 900; color: #6b7280; text-transform: uppercase; margin-bottom: 1.5rem; letter-spacing: 0.5px;">${order.items.length} ITEMS IN ORDER</div>
                                ${order.items.map(i => `
                                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.25rem;">
                                        <div style="display: flex; gap: 1rem; align-items: center;">
                                            <div style="width: 50px; height: 50px; border-radius: 50%; background: #f3f4f6; overflow: hidden; border: 1px solid #e5e7eb;">
                                                <img src="${resolveImageUrl(i.image_url) || 'https://images.unsplash.com/photo-1546069901-ba9599a7e63c?q=80&w=100'}" style="width: 100%; height: 100%; object-fit: cover;">
                                            </div>
                                            <div>
                                                <div style="font-size: 1rem; font-weight: 700; color: #111827; margin-bottom: 0.2rem;">${i.menu_item_name}</div>
                                                <div style="font-size: 0.85rem; color: #6b7280;">Quantity: <span style="font-weight: 700; color: #374151;">${i.quantity}</span></div>
                                            </div>
                                        </div>
                                        <div style="font-size: 1.1rem; font-weight: 900; color: #111827;">₹${(i.price_at_order * i.quantity).toFixed(2)}</div>
                                    </div>
                                `).join('')}
                            </div>

                            <div class="mealpe-section" style="background: #fafbfc;">
                                <div style="font-size: 0.8rem; font-weight: 900; color: #6b7280; text-transform: uppercase; margin-bottom: 1rem; letter-spacing: 0.5px;">Bill Details</div>
                                <div style="display: flex; justify-content: space-between; align-items: center; font-size: 1.2rem; font-weight: 900; color: #111827; margin-bottom: 1.5rem; padding-bottom: 1.5rem; border-bottom: 1px dashed #e5e7eb;">
                                    <span>Item Total</span>
                                    <div style="display: flex; flex-direction: column; align-items: flex-end;">
                                        <span style="color: var(--dominos-red);">₹${order.total_amount.toFixed(2)}</span>
                                        ${(isPending || order.status === 'preparing') ? (order.pickup_time ? `
                                            <div class="admin-timer-badge" 
                                                 style="margin-top: 0.5rem; transform: scale(0.9); transform-origin: right;"
                                                 data-deadline="${getDeadline(order.created_at, order.pickup_time)}">
                                                --:--
                                            </div>
                                        ` : `
                                            <div class="admin-timer-badge" 
                                                 style="margin-top: 0.5rem; transform: scale(0.9); transform-origin: right; background: #f0fdf4; color: #166534; border-color: #bbf7d0;"
                                                 data-start-time="${order.created_at}">
                                                --:--
                                            </div>
                                        `) : ''}
                                    </div>
                                </div>
                                
                                ${isCancelled ? `
                                <div style="background: #fff1f2; color: #ef4444; padding: 1rem; border-radius: 8px; margin-bottom: 0.5rem; display: flex; justify-content: space-between; align-items: center; font-weight: 700;">
                                    <span>Cancellation Fee (50%)</span>
                                    <span>-₹${(order.total_amount * 0.5).toFixed(2)}</span>
                                </div>
                                <div style="background: #eef2ff; color: #4f46e5; padding: 1rem; border-radius: 8px; margin-bottom: 1.5rem; display: flex; justify-content: space-between; align-items: center; font-weight: 700;">
                                    <span>${order.refund_amount > 0 ? 'Refund Processed' : 'Refund Successfully'}</span>
                                    <span>₹${(order.total_amount * 0.5).toFixed(2)}</span>
                                </div>
                                ` : ''}

                                <div style="display: flex; gap: 1rem; justify-content: flex-end;">
                                    <button onclick="showBill(${order.id})" class="btn-outline" style="padding: 0.75rem 2rem; border-radius: 8px; border: 1px solid var(--dominos-blue); color: var(--dominos-blue); font-weight: 700; cursor: pointer;">View Bill</button>
                                    ${isPending ? `<button onclick="cancelOrder(${order.id}, ${order.total_amount})" class="btn-outline" style="padding: 0.75rem 2rem; border-radius: 8px; border: 1px solid #ef4444; color: #ef4444; font-weight: 700; cursor: pointer;">Cancel Order</button>` : ''}
                                    ${isDelivered ? `<button onclick="showRatingModal(${order.id})" class="btn-primary" style="padding: 0.75rem 2rem; border-radius: 8px; border: none; background: #4f46e5; color: white; font-weight: 700; cursor: pointer;">Rate Order</button>` : ''}
                                </div>
                            </div>
                        </div>
                    `;
                }).join('')}
                </div>
            </div>
        `).join('');
    } catch (err) {
        console.error(err);
        document.getElementById('history-container').innerHTML = '<div style="color: var(--dominos-red); text-align: center; padding: 2rem;">Failed to load history. Please try again later.</div>';
    }
}

async function cancelOrder(orderId, totalAmount) {
    const refundAmount = (totalAmount * 0.5).toFixed(2);
    if (!confirm(`Are you sure you want to cancel this order?\n\nYou will receive a 50% refund for this cancellation. \n\nExpected Refund amount: ₹${refundAmount}.`)) return;
    try {
        const result = await apiFetch(`/orders/${orderId}/cancel`, { method: 'POST' });
        showToast('Order Cancelled', `Your order was cancelled. Your refund of ₹${refundAmount} will be processed soon.`);
        
        // If this was the active timer, dismiss it
        const timerData = localStorage.getItem('activePickupTimer');
        if (timerData) {
            const timer = JSON.parse(timerData);
            if (timer.orderId == orderId) dismissActiveTimer();
        }

        // Clean up lastActiveOrderId
        try {
            const lastOrder = JSON.parse(localStorage.getItem('lastActiveOrderId') || '{}');
            if (lastOrder.orderId == orderId) localStorage.removeItem('lastActiveOrderId');
        } catch(e) {}

        loadHistory(); // Refresh the list
    } catch (err) {
        alert(err.message);
    }
}

function toggleHistory() {
    const modal = document.getElementById('history-modal');
    const isVisible = modal.style.display !== 'none';
    modal.style.display = isVisible ? 'none' : 'flex';
    document.body.style.overflow = isVisible ? 'auto' : 'hidden'; // Prevent double scrollbar
    if (!isVisible) loadHistory();
}

// ====== Rating Modal Logic ======
let currentRating = 5;
let currentFeedbackOrderId = null;

function initRatingStars() {
    document.querySelectorAll('#star-row span').forEach(s => {
        s.onclick = () => {
            const v = parseInt(s.dataset.star);
            currentRating = v;
            updateStars(v);
        };
    });
}

function updateStars(n) {
    document.querySelectorAll('#star-row span').forEach(s => {
        const v = parseInt(s.dataset.star);
        s.textContent = v <= n ? '★' : '☆';
        s.style.color = v <= n ? 'gold' : 'inherit';
    });
}

function showRatingModal(orderId = null) {
    currentFeedbackOrderId = orderId;
    currentRating = 5;
    updateStars(5);
    document.getElementById('rating-review').value = '';
    const modal = document.getElementById('rating-modal');
    modal.style.display = 'flex';
    // Defensive re-apply in case other scripts briefly toggle display
    setTimeout(() => { if (modal.style.display !== 'flex') modal.style.display = 'flex'; }, 200);
    setTimeout(() => { if (modal.style.display !== 'flex') modal.style.display = 'flex'; }, 800);
}

function closeRatingModal() {
    currentFeedbackOrderId = null;
    document.getElementById('rating-modal').style.display = 'none';
}

function initFeedbackSubmit() {
    document.getElementById('submit-feedback').onclick = async () => {
        try {
            const review = document.getElementById('rating-review').value.trim();
            await apiFetch('/feedback/', { method: 'POST', body: JSON.stringify({ order_id: currentFeedbackOrderId, rating: currentRating, review }) });
            closeRatingModal();
            showToast('Thanks!', 'Your feedback was submitted.');
        } catch (err) {
            alert('Failed to submit feedback: ' + err.message);
        }
    };
}

function getAbsolutePickupTime(pickupTime, startTime = null) {
    const match = pickupTime.match(/(\d+)/);
    if (!match) return "";
    const minutes = parseInt(match[1]);
    const date = startTime ? formatLocalDate(startTime, true) : new Date();
    date.setMinutes(date.getMinutes() + minutes);
    return `(Approx. ${date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })})`;
}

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

// ====== Floating Pickup Timer Logic ======
let pickupTimerInterval = null;

function initPickupTimer() {
    const timerData = localStorage.getItem('activePickupTimer');
    if (!timerData) return;

    try {
        const timer = JSON.parse(timerData);
        const user = AuthService.getUser();
        if (user && timer.username && timer.username !== user.username) {
            dismissActiveTimer();
            return;
        }
        
        let createdAt = formatLocalDate(timer.createdAt, true); // Fallback if old data
        
        const now = Date.now();
        const diff = timer.deadline - now;

        if (diff <= 0) {
            // Already expired, auto-cancel immediately
            handleOvertimeCancel(timer.orderId);
            return;
        }

        showTimerWidget(timer);
    } catch (e) {
        console.error('Timer init error:', e);
        localStorage.removeItem('activePickupTimer');
    }
}

function showTimerWidget(timer) {
    const container = document.getElementById('active-timer-container');
    if (!container) return;

    if (pickupTimerInterval) clearInterval(pickupTimerInterval);

    container.innerHTML = `
        <div class="active-timer-banner" id="active-timer-banner">
            <div class="timer-banner-content">
                <div class="timer-banner-icon">⏳</div>
                <div class="timer-banner-text">
                    <h4>Active Order Pickup</h4>
                    <p>Order #${timer.orderId} · Pickup in ${timer.pickupTime}</p>
                    <div style="display: flex; gap: 0.5rem; margin-top: 0.5rem;">
                        <button onclick="delayOrder(${timer.orderId}, 2)" style="background: rgba(255,255,255,0.2); border: none; color: white; padding: 0.2rem 0.5rem; border-radius: 4px; font-size: 0.7rem; cursor: pointer; font-weight: 700;">+2m</button>
                        <button onclick="delayOrder(${timer.orderId}, 5)" style="background: rgba(255,255,255,0.3); border: none; color: white; padding: 0.2rem 0.5rem; border-radius: 4px; font-size: 0.7rem; cursor: pointer; font-weight: 700;">+5m</button>
                    </div>
                </div>
            </div>
            <div class="timer-banner-display" id="timer-display">--:--</div>
        </div>
    `;

    // Start countdown
    pickupTimerInterval = setInterval(() => {
        const now = Date.now();
        const diff = timer.deadline - now;
        const display = document.getElementById('timer-display');
        const banner = document.getElementById('active-timer-banner');

        if (!display || !banner) {
            clearInterval(pickupTimerInterval);
            return;
        }

        if (diff <= 0) {
            clearInterval(pickupTimerInterval);
            display.textContent = '00:00';
            handleOvertimeCancel(timer.orderId);
            return;
        }

        const mins = Math.floor(diff / 60000);
        const secs = Math.floor((diff % 60000) / 1000);
        display.textContent = `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;

        // Turn red when < 60s remaining
        if (diff < 60000) {
            banner.classList.add('expiring');
            if (!banner.dataset.alerted) {
                showToast('⚠️ Pickup Soon!', 'Only 1 minute left for your pickup! Please arrive soon to avoid cancellation.', 10000);
                banner.dataset.alerted = 'true';
            }
        } else {
            banner.classList.remove('expiring');
            delete banner.dataset.alerted;
        }
    }, 250);
}

async function delayOrder(orderId, mins) {
    try {
        await apiFetch(`/orders/${orderId}/delay?minutes=${mins}`, { method: 'POST' });
        // Update active timer local storage if match
        const timerData = localStorage.getItem('activePickupTimer');
        if (timerData) {
            const timer = JSON.parse(timerData);
            if (timer.orderId == orderId) {
                timer.deadline += (mins * 60000);
                localStorage.setItem('activePickupTimer', JSON.stringify(timer));
                // Re-initialize UI
                initPickupTimer();
            }
        }
        showToast('Time Added! 🕒', `Added +${mins}m to your pickup time.`);
        loadHistory();
    } catch (err) {
        alert(err.message);
    }
}

async function handleOvertimeCancel(orderId) {
    try {
        const result = await apiFetch(`/orders/${orderId}/overtime-cancel`, { method: 'POST' });
        const refundAmt = (result.refund_amount || result.total_amount * 0.5).toFixed(2);
        showToast('⏰ Order Auto-Cancelled', `Order #${orderId} was cancelled due to overtime. Refund of ₹${refundAmt} will be processed.`, 8000);
    } catch (err) {
        console.error('Overtime cancel failed:', err);
        // If it's already cancelled or completed, we just want to clean up
        if (err.message.includes('Only pending') || err.message.includes('at this stage')) {
            console.log('Order already processed, cleaning up timer.');
        } else {
            showToast('Timer Expired', `Order #${orderId} pickup time has expired. Please check your order status.`, 6000);
        }
    }

    dismissActiveTimer();

    // Clean up lastActiveOrderId
    try {
        const lastOrder = JSON.parse(localStorage.getItem('lastActiveOrderId') || '{}');
        if (lastOrder.orderId == orderId) localStorage.removeItem('lastActiveOrderId');
    } catch(e) {}

    // Refresh history if visible
    const historyModal = document.getElementById('history-modal');
    if (historyModal && historyModal.style.display !== 'none') {
        loadHistory();
    }
}

function dismissActiveTimer() {
    // Clean up timer
    localStorage.removeItem('activePickupTimer');
    if (pickupTimerInterval) clearInterval(pickupTimerInterval);
    pickupTimerInterval = null;

    // Clear the container
    const container = document.getElementById('active-timer-container');
    if (container) container.innerHTML = '';
}

// ====== All Intervals ======
function startDashboardIntervals() {
    // Live Timer Logic (data-deadline countdown)
    setInterval(() => {
        document.querySelectorAll('[data-deadline]').forEach(el => {
            const deadline = parseInt(el.dataset.deadline);
            const now = Date.now();
            const diff = deadline - now;

            if (diff <= 0) {
                el.textContent = "00:00";
                if (el.classList.contains('admin-timer-badge')) {
                    el.classList.add('overdue');
                }
                return;
            }

            const mins = Math.floor(diff / 60000);
            const secs = Math.floor((diff % 60000) / 1000);
            
            if (el.classList.contains('admin-timer-badge')) {
                el.textContent = `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
                if (diff < 60000) el.classList.add('urgent');
                else el.classList.remove('urgent');
            } else {
                el.textContent = `${mins}m ${secs}s`;
            }
        });

        // Background History Stopwatch Update
        document.querySelectorAll('[data-start-time]').forEach(el => {
            el.textContent = getElapsed(el.dataset.startTime);
        });
    }, 1000);

    // Polling for Order Status (e.g., stopping timer when admin marks READY)
    setInterval(async () => {
        const timerData = localStorage.getItem('activePickupTimer');
        if (!timerData) return;

        try {
            const timer = JSON.parse(timerData);
            const user = AuthService.getUser();
            if (user && timer.username && timer.username !== user.username) {
                dismissActiveTimer();
                return;
            }

            const order = await apiFetch(`/orders/${timer.orderId}`);
            
            // If order is no longer pending/preparing, stop and remove the timer
            if (order.status !== 'pending' && order.status !== 'preparing') {
                console.log(`Order #${timer.orderId} is ${order.status}. Stopping timer.`);
                dismissActiveTimer();
                
                // Show a notification if it was marked READY or PICKED UP
                if (order.status === 'completed') {
                    showToast('Order Ready! ✅', `Your Order #${timer.orderId} is ready for pickup!`, 10000);
                } else if (order.status === 'delivered') {
                    showToast('Successfully Picked Up! 🍔', `Enjoy your meal! Your Order #${timer.orderId} has been collected.`, 12000);
                }

                // Also clean up lastActiveOrderId if it matches
                try {
                    const lastOrder = JSON.parse(localStorage.getItem('lastActiveOrderId') || '{}');
                    if (lastOrder.orderId == timer.orderId) {
                        localStorage.removeItem('lastActiveOrderId');
                    }
                } catch(e) {}

                // Refresh history if visible
                const historyModal = document.getElementById('history-modal');
                if (historyModal && historyModal.style.display !== 'none') {
                    loadHistory();
                }
            }
        } catch (e) {
            console.error('Status poll error:', e);
        }
    }, 10000); // Check every 10 seconds

    // Independent Polling for Orders Without Pickup Timer
    setInterval(async () => {
        const lastOrderData = localStorage.getItem('lastActiveOrderId');
        if (!lastOrderData) return;

        // Skip if the activePickupTimer already covers this order
        const timerData = localStorage.getItem('activePickupTimer');
        
        try {
            const lastOrder = JSON.parse(lastOrderData);
            const user = AuthService.getUser();
            if (user && lastOrder.username && lastOrder.username !== user.username) {
                localStorage.removeItem('lastActiveOrderId');
                return;
            }

            // If timer-based polling is already handling this order, skip
            if (timerData) {
                const timer = JSON.parse(timerData);
                if (timer.orderId == lastOrder.orderId) return;
            }

            const order = await apiFetch(`/orders/${lastOrder.orderId}`);
            
            if (order.status !== 'pending' && order.status !== 'preparing') {
                console.log(`[Independent Poll] Order #${lastOrder.orderId} is ${order.status}.`);
                localStorage.removeItem('lastActiveOrderId');
                
                if (order.status === 'completed') {
                    showToast('Order Ready! ✅', `Your Order #${lastOrder.orderId} is ready for pickup!`, 10000);
                } else if (order.status === 'delivered') {
                    showToast('Successfully Picked Up! 🍔', `Enjoy your meal! Your Order #${lastOrder.orderId} has been collected.`, 12000);
                }

                // Refresh history if visible
                const historyModal = document.getElementById('history-modal');
                if (historyModal && historyModal.style.display !== 'none') {
                    loadHistory();
                }
            }
        } catch (e) {
            console.error('Independent status poll error:', e);
        }
    }, 10000); // Check every 10 seconds
}

// ====== Page Initialization ======
window.onload = () => {
    const user = AuthService.getUser();
    if (!user) window.location.href = 'index.html';
    document.getElementById('user-display').textContent = `WELCOME, ${user.username.toUpperCase()}`;
    
    // Load cart from sessionStorage if returning from payment
    const savedCart = sessionStorage.getItem('checkoutCart');
    if (savedCart) {
        try {
            cart = JSON.parse(savedCart);
            updateCartUI();
        } catch (e) { console.error(e); }
    }
    
    loadMenu();
    initPickupTimer();
    initRatingStars();
    initFeedbackSubmit();
    startDashboardIntervals();
};

document.getElementById('logout-btn').onclick = () => {
    AuthService.logout();
    window.location.href = 'index.html';
};
