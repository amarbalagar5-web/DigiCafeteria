document.addEventListener('DOMContentLoaded', () => {
    let user = null;
    try {
        user = AuthService.getUser();
    } catch (e) {
        console.error("Auth check failed:", e);
        AuthService.logout(); // Clear malformed data
        return;
    }

    const currentPath = window.location.pathname;
    const pathBase = currentPath.split('/').pop() || 'index.html';

    // Redirect to index if not logged in and not on a public page
    const isPublicPage = pathBase === 'index.html' || pathBase === '' 
                      || pathBase === 'login.html' || pathBase === 'register.html' 
                      || pathBase === 'admin-login.html';
    
    if (!user && !isPublicPage) {
        window.location.href = 'index.html';
        return;
    }

    // Redirect to dashboard if logged in as customer but trying to access admin
    if (user) {
        const isAdminPage = pathBase === 'admin.html';
        const isUserPage = pathBase === 'dashboard.html';
        
        if (isAdminPage && user.role !== 'admin') {
            window.location.href = 'dashboard.html';
            return;
        }
        
        // If logged in and on index or auth pages, redirect to appropriate dashboard
        if (isPublicPage) {
            window.location.href = user.role === 'admin' ? 'admin.html' : 'dashboard.html';
        }
    }
});
