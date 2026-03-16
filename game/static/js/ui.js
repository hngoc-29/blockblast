/**
 * Block Blast - UI Controller
 * Handles modals, auth, leaderboard, and UI interactions
 */

let currentUser = null;
let currentLeaderboardType = 'global';

// Modal functions
function openModal(modalId) {
    document.getElementById(modalId).classList.add('active');
}

function closeModal(modalId) {
    document.getElementById(modalId).classList.remove('active');
}

function showGameOverModal(score, combo, lines, rank = null) {
    document.getElementById('finalScore').textContent = score;
    document.getElementById('finalCombo').textContent = combo;
    document.getElementById('finalLines').textContent = lines;
    
    const rankDisplay = document.getElementById('rankDisplay');
    if (rank) {
        rankDisplay.textContent = `Global Rank: #${rank}`;
        rankDisplay.style.display = 'block';
    } else {
        rankDisplay.style.display = 'none';
    }
    
    openModal('gameOverModal');
    
    // Reload leaderboard
    loadLeaderboard();
}

// Authentication
async function checkAuth() {
    try {
        const response = await fetch('/api/current-user');
        const data = await response.json();
        
        if (data.username) {
            currentUser = data;
            updateAuthUI(true, data.username);
            loadProfile();
        } else {
            currentUser = null;
            updateAuthUI(false);
        }
    } catch (error) {
        console.error('Error checking auth:', error);
        updateAuthUI(false);
    }
}

function updateAuthUI(isLoggedIn, username = '') {
    const usernameEl = document.getElementById('username');
    const loginBtn = document.getElementById('loginBtn');
    const registerBtn = document.getElementById('registerBtn');
    const logoutBtn = document.getElementById('logoutBtn');
    
    if (isLoggedIn) {
        usernameEl.textContent = `Welcome, ${username}!`;
        loginBtn.style.display = 'none';
        registerBtn.style.display = 'none';
        logoutBtn.style.display = 'inline-block';
    } else {
        usernameEl.textContent = 'Not logged in';
        loginBtn.style.display = 'inline-block';
        registerBtn.style.display = 'inline-block';
        logoutBtn.style.display = 'none';
    }
}

// Login form handler
document.getElementById('loginForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const username = document.getElementById('loginUsername').value;
    const password = document.getElementById('loginPassword').value;
    
    try {
        const response = await fetch('/api/login', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCookie('csrftoken')
            },
            body: JSON.stringify({ username, password })
        });
        
        const data = await response.json();
        
        if (data.success) {
            closeModal('loginModal');
            await checkAuth();
            alert('Login successful!');
        } else {
            alert(data.error || 'Login failed');
        }
    } catch (error) {
        console.error('Login error:', error);
        alert('Login failed');
    }
});

// Register form handler
document.getElementById('registerForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const username = document.getElementById('registerUsername').value;
    const password = document.getElementById('registerPassword').value;
    
    if (username.length < 3 || password.length < 6) {
        alert('Username must be at least 3 characters and password at least 6 characters');
        return;
    }
    
    try {
        const response = await fetch('/api/register', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCookie('csrftoken')
            },
            body: JSON.stringify({ username, password })
        });
        
        const data = await response.json();
        
        if (data.success) {
            closeModal('registerModal');
            await checkAuth();
            alert('Registration successful!');
        } else {
            alert(data.error || 'Registration failed');
        }
    } catch (error) {
        console.error('Registration error:', error);
        alert('Registration failed');
    }
});

// Button event listeners
document.getElementById('loginBtn').addEventListener('click', () => {
    openModal('loginModal');
});

document.getElementById('registerBtn').addEventListener('click', () => {
    openModal('registerModal');
});

document.getElementById('logoutBtn').addEventListener('click', async () => {
    try {
        await fetch('/api/logout', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCookie('csrftoken')
            }
        });
        
        currentUser = null;
        updateAuthUI(false);
        alert('Logged out successfully');
    } catch (error) {
        console.error('Logout error:', error);
    }
});

document.getElementById('newGameBtn').addEventListener('click', () => {
    startNewGame();
});

document.getElementById('dailyChallengeBtn').addEventListener('click', async () => {
    try {
        const response = await fetch('/api/daily-challenge');
        const data = await response.json();
        
        if (data.challenge) {
            const seed = data.challenge.seed;
            startNewGame(seed, null);
            alert('Starting Daily Challenge! Same puzzle for everyone today.');
        }
    } catch (error) {
        console.error('Error loading daily challenge:', error);
    }
});

// Leaderboard
async function loadLeaderboard(type = 'global') {
    currentLeaderboardType = type;
    
    const list = document.getElementById('leaderboardList');
    list.innerHTML = '<div class="flex justify-center py-8"><div class="spinner"></div></div>';
    
    try {
        const response = await fetch(`/api/leaderboard?type=${type}&limit=50`);
        const data = await response.json();
        
        if (data.length === 0) {
            list.innerHTML = '<p class="text-center text-white text-opacity-60 py-8">No scores yet. Be the first!</p>';
            return;
        }
        
        let html = '';
        for (const entry of data) {
            const rankClass = entry.rank <= 3 ? `rank-${entry.rank}` : '';
            html += `
                <div class="leaderboard-entry">
                    <div class="flex items-center gap-3">
                        <div class="rank-badge ${rankClass}" style="${entry.rank > 3 ? 'background: rgba(255,255,255,0.2)' : ''}">
                            ${entry.rank}
                        </div>
                        <div>
                            <div class="font-semibold text-white">${escapeHtml(entry.username)}</div>
                            <div class="text-xs text-white text-opacity-60">
                                Combo: ${entry.combo_max} • Lines: ${entry.lines_cleared}
                            </div>
                        </div>
                    </div>
                    <div class="text-right">
                        <div class="font-bold text-white text-lg">${entry.score}</div>
                        <div class="text-xs text-white text-opacity-60">
                            ${formatDate(entry.created_at)}
                        </div>
                    </div>
                </div>
            `;
        }
        
        list.innerHTML = html;
    } catch (error) {
        console.error('Error loading leaderboard:', error);
        list.innerHTML = '<p class="text-center text-red-400 py-8">Error loading leaderboard</p>';
    }
}

// Leaderboard type buttons
document.querySelectorAll('.leaderboard-type').forEach(btn => {
    btn.addEventListener('click', (e) => {
        const type = e.target.getAttribute('data-type');
        
        // Update active state
        document.querySelectorAll('.leaderboard-type').forEach(b => {
            b.classList.remove('btn-primary');
            b.classList.add('btn-secondary');
        });
        e.target.classList.remove('btn-secondary');
        e.target.classList.add('btn-primary');
        
        loadLeaderboard(type);
    });
});

// Profile
async function loadProfile() {
    if (!currentUser) {
        document.getElementById('profileContent').innerHTML = 
            '<p class="text-center py-8 text-white text-opacity-60">Login to view your profile</p>';
        return;
    }
    
    try {
        const response = await fetch('/api/profile');
        const data = await response.json();
        
        const stats = data.stats;
        const achievements = data.achievements || [];
        
        let html = `
            <div class="space-y-4">
                <div class="text-center mb-6">
                    <h3 class="text-2xl font-bold text-white mb-2">${escapeHtml(stats.username)}</h3>
                    <div class="text-white text-opacity-80">Rank: #${data.rank || 'N/A'}</div>
                </div>
                
                <div class="grid grid-cols-2 gap-3">
                    <div class="bg-white bg-opacity-10 rounded-lg p-3">
                        <div class="text-white text-opacity-60 text-xs">Best Score</div>
                        <div class="text-2xl font-bold text-white">${stats.best_score}</div>
                    </div>
                    <div class="bg-white bg-opacity-10 rounded-lg p-3">
                        <div class="text-white text-opacity-60 text-xs">Total Games</div>
                        <div class="text-2xl font-bold text-white">${stats.total_games}</div>
                    </div>
                    <div class="bg-white bg-opacity-10 rounded-lg p-3">
                        <div class="text-white text-opacity-60 text-xs">Avg Score</div>
                        <div class="text-2xl font-bold text-white">${stats.average_score}</div>
                    </div>
                    <div class="bg-white bg-opacity-10 rounded-lg p-3">
                        <div class="text-white text-opacity-60 text-xs">Max Combo</div>
                        <div class="text-2xl font-bold text-white">${stats.highest_combo}</div>
                    </div>
                </div>
                
                <div class="bg-white bg-opacity-10 rounded-lg p-3">
                    <div class="text-white text-opacity-60 text-xs">Total Lines Cleared</div>
                    <div class="text-2xl font-bold text-white">${stats.total_lines_cleared}</div>
                </div>
        `;
        
        if (achievements.length > 0) {
            html += `
                <div class="mt-6">
                    <h4 class="text-lg font-semibold text-white mb-3">Achievements</h4>
                    <div class="space-y-2">
            `;
            
            for (const ach of achievements) {
                html += `
                    <div class="bg-white bg-opacity-10 rounded-lg p-3 flex items-center gap-3">
                        <div class="text-3xl">${ach.achievement.icon}</div>
                        <div>
                            <div class="font-semibold text-white">${escapeHtml(ach.achievement.name)}</div>
                            <div class="text-xs text-white text-opacity-60">${escapeHtml(ach.achievement.description)}</div>
                        </div>
                    </div>
                `;
            }
            
            html += `
                    </div>
                </div>
            `;
        }
        
        html += '</div>';
        
        document.getElementById('profileContent').innerHTML = html;
    } catch (error) {
        console.error('Error loading profile:', error);
        document.getElementById('profileContent').innerHTML = 
            '<p class="text-center text-red-400 py-8">Error loading profile</p>';
    }
}

// Tab switching
document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', (e) => {
        const tab = e.target.getAttribute('data-tab');
        
        // Update buttons
        document.querySelectorAll('.tab-btn').forEach(b => {
            b.classList.remove('btn-primary');
            b.classList.add('btn-secondary');
        });
        e.target.classList.remove('btn-secondary');
        e.target.classList.add('btn-primary');
        
        // Update content
        document.querySelectorAll('.tab-content').forEach(content => {
            content.style.display = 'none';
        });
        
        if (tab === 'leaderboard') {
            document.getElementById('leaderboardTab').style.display = 'block';
        } else if (tab === 'profile') {
            document.getElementById('profileTab').style.display = 'block';
            loadProfile();
        }
    });
});

// Utility functions
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function formatDate(dateString) {
    const date = new Date(dateString);
    const now = new Date();
    const diff = now - date;
    
    const minutes = Math.floor(diff / 60000);
    const hours = Math.floor(diff / 3600000);
    const days = Math.floor(diff / 86400000);
    
    if (minutes < 60) {
        return `${minutes}m ago`;
    } else if (hours < 24) {
        return `${hours}h ago`;
    } else if (days < 7) {
        return `${days}d ago`;
    } else {
        return date.toLocaleDateString();
    }
}

function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

// Close modals on outside click
document.querySelectorAll('.modal').forEach(modal => {
    modal.addEventListener('click', (e) => {
        if (e.target === modal) {
            modal.classList.remove('active');
        }
    });
});
