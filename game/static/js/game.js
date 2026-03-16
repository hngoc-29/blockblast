/**
 * Block Blast - Client-side Game Engine
 * Matches server-side validation logic
 */

// Block piece templates (must match server)
const PIECE_TEMPLATES = [
    [[1]],
    [[1, 1]],
    [[1], [1]],
    [[1, 1, 1]],
    [[1], [1], [1]],
    [[1, 0], [1, 1]],
    [[0, 1], [1, 1]],
    [[1, 1], [1, 0]],
    [[1, 1], [0, 1]],
    [[1, 1, 1], [0, 1, 0]],
    [[0, 1], [1, 1], [0, 1]],
    [[1, 1], [1, 1]],
    [[1, 1, 1], [1, 1, 1]],
    [[1, 0, 0], [1, 0, 0], [1, 1, 1]],
    [[0, 0, 1], [0, 0, 1], [1, 1, 1]],
];

class BlockPiece {
    constructor(shape, pieceId) {
        this.shape = shape;
        this.pieceId = pieceId;
        this.width = shape[0] ? shape[0].length : 0;
        this.height = shape.length;
    }
    
    rotate(times = 1) {
        let shape = this.shape;
        for (let i = 0; i < times % 4; i++) {
            const rotated = [];
            for (let x = 0; x < shape[0].length; x++) {
                const row = [];
                for (let y = shape.length - 1; y >= 0; y--) {
                    row.push(shape[y][x]);
                }
                rotated.push(row);
            }
            shape = rotated;
        }
        return new BlockPiece(shape, this.pieceId);
    }
    
    getCells() {
        const cells = [];
        for (let y = 0; y < this.shape.length; y++) {
            for (let x = 0; x < this.shape[y].length; x++) {
                if (this.shape[y][x]) {
                    cells.push({ x, y });
                }
            }
        }
        return cells;
    }
}

class SeededRandom {
    constructor(seed) {
        this.seed = seed;
    }
    
    next() {
        this.seed = (this.seed * 9301 + 49297) % 233280;
        return this.seed / 233280;
    }
    
    choice(array) {
        return array[Math.floor(this.next() * array.length)];
    }
}

class BlockBlastGame {
    constructor(canvas, seed = null) {
        this.canvas = canvas;
        this.ctx = canvas.getContext('2d');
        this.gridSize = 8;
        this.cellSize = canvas.width / this.gridSize;
        
        // Game state
        this.grid = Array(this.gridSize).fill(null).map(() => Array(this.gridSize).fill(0));
        this.score = 0;
        this.linesCleared = 0;
        this.currentCombo = 0;
        this.comboMax = 0;
        this.movesCount = 0;
        this.gameOver = false;
        
        // Anti-cheat
        this.seed = seed || Date.now();
        this.rng = new SeededRandom(this.seed);
        this.sessionToken = null;
        this.moves = [];
        this.startTime = Date.now();
        
        // Pieces
        this.availablePieces = [];
        this.pieceIndex = 0;
        this.piecesPerRound = 3;
        
        // UI state
        this.selectedPiece = null;
        this.draggedPiece = null;
        this.previewPos = null;
        this.isDragging = false;
        
        // Colors
        this.colors = {
            grid: '#1F2937',
            gridLine: '#374151',
            block: '#6366F1',
            blockHover: '#818CF8',
            piece: '#8B5CF6',
            piecePreview: 'rgba(139, 92, 246, 0.5)',
            clear: '#10B981'
        };
        
        this.setupEventListeners();
        this.generatePieces();
        this.render();
    }
    
    generatePieces() {
        this.availablePieces = [];
        for (let i = 0; i < this.piecesPerRound; i++) {
            const template = this.rng.choice(PIECE_TEMPLATES);
            const piece = new BlockPiece(JSON.parse(JSON.stringify(template)), this.pieceIndex++);
            this.availablePieces.push(piece);
        }
    }
    
    canPlacePiece(piece, gridX, gridY) {
        const cells = piece.getCells();
        for (const cell of cells) {
            const x = gridX + cell.x;
            const y = gridY + cell.y;
            
            if (x < 0 || x >= this.gridSize || y < 0 || y >= this.gridSize) {
                return false;
            }
            
            if (this.grid[y][x] !== 0) {
                return false;
            }
        }
        return true;
    }
    
    placePiece(piece, gridX, gridY) {
        if (!this.canPlacePiece(piece, gridX, gridY)) {
            return false;
        }
        
        // Record move
        this.moves.push({
            piece_id: piece.pieceId,
            rotation: 0,
            x: gridX,
            y: gridY
        });
        
        // Place on grid
        const cells = piece.getCells();
        for (const cell of cells) {
            this.grid[gridY + cell.y][gridX + cell.x] = 1;
        }
        
        this.movesCount++;
        
        // Check for clears
        const linesCleared = this.checkAndClearLines();
        
        if (linesCleared > 0) {
            this.linesCleared += linesCleared;
            this.currentCombo++;
            this.comboMax = Math.max(this.comboMax, this.currentCombo);
            
            const baseScore = linesCleared * 10;
            const comboBonus = this.currentCombo * 5;
            this.score += baseScore + comboBonus;
        } else {
            this.currentCombo = 0;
        }
        
        // Base placement score
        this.score += cells.length;
        
        // Remove used piece
        this.availablePieces = this.availablePieces.filter(p => p.pieceId !== piece.pieceId);
        
        // Generate new pieces if needed
        if (this.availablePieces.length === 0) {
            this.generatePieces();
        }
        
        // Check game over
        this.checkGameOver();
        
        this.updateUI();
        return true;
    }
    
    checkAndClearLines() {
        let cleared = 0;
        const rowsToClear = [];
        const colsToClear = [];
        
        // Check rows
        for (let y = 0; y < this.gridSize; y++) {
            if (this.grid[y].every(cell => cell !== 0)) {
                rowsToClear.push(y);
            }
        }
        
        // Check columns
        for (let x = 0; x < this.gridSize; x++) {
            if (this.grid.every(row => row[x] !== 0)) {
                colsToClear.push(x);
            }
        }
        
        // Clear rows
        for (const y of rowsToClear) {
            for (let x = 0; x < this.gridSize; x++) {
                this.grid[y][x] = 0;
            }
            cleared++;
        }
        
        // Clear columns
        for (const x of colsToClear) {
            for (let y = 0; y < this.gridSize; y++) {
                this.grid[y][x] = 0;
            }
            cleared++;
        }
        
        return cleared;
    }
    
    checkGameOver() {
        for (const piece of this.availablePieces) {
            for (let rotation = 0; rotation < 4; rotation++) {
                const rotated = piece.rotate(rotation);
                for (let y = 0; y < this.gridSize; y++) {
                    for (let x = 0; x < this.gridSize; x++) {
                        if (this.canPlacePiece(rotated, x, y)) {
                            return false;
                        }
                    }
                }
            }
        }
        
        this.gameOver = true;
        this.onGameOver();
        return true;
    }
    
    setupEventListeners() {
        this.canvas.addEventListener('mousedown', this.handleMouseDown.bind(this));
        this.canvas.addEventListener('mousemove', this.handleMouseMove.bind(this));
        this.canvas.addEventListener('mouseup', this.handleMouseUp.bind(this));
        this.canvas.addEventListener('mouseleave', this.handleMouseLeave.bind(this));
        
        // Touch support
        this.canvas.addEventListener('touchstart', this.handleTouchStart.bind(this));
        this.canvas.addEventListener('touchmove', this.handleTouchMove.bind(this));
        this.canvas.addEventListener('touchend', this.handleTouchEnd.bind(this));
    }
    
    getCanvasPos(clientX, clientY) {
        const rect = this.canvas.getBoundingClientRect();
        return {
            x: clientX - rect.left,
            y: clientY - rect.top
        };
    }
    
    getGridPos(canvasX, canvasY) {
        return {
            x: Math.floor(canvasX / this.cellSize),
            y: Math.floor(canvasY / this.cellSize)
        };
    }
    
    handleMouseDown(e) {
        const pos = this.getCanvasPos(e.clientX, e.clientY);
        
        // Check if clicking on a piece in the piece area
        const pieceY = this.gridSize * this.cellSize + 40;
        if (pos.y > pieceY) {
            const pieceIndex = Math.floor((pos.x - 20) / 140);
            if (pieceIndex >= 0 && pieceIndex < this.availablePieces.length) {
                this.selectedPiece = this.availablePieces[pieceIndex];
                this.draggedPiece = this.selectedPiece;
                this.isDragging = true;
            }
        }
    }
    
    handleMouseMove(e) {
        const pos = this.getCanvasPos(e.clientX, e.clientY);
        
        if (this.isDragging && this.draggedPiece) {
            const gridPos = this.getGridPos(pos.x, pos.y);
            
            if (gridPos.x >= 0 && gridPos.x < this.gridSize && 
                gridPos.y >= 0 && gridPos.y < this.gridSize) {
                this.previewPos = gridPos;
            } else {
                this.previewPos = null;
            }
            
            this.render();
        }
    }
    
    handleMouseUp(e) {
        if (this.isDragging && this.draggedPiece && this.previewPos) {
            this.placePiece(this.draggedPiece, this.previewPos.x, this.previewPos.y);
        }
        
        this.isDragging = false;
        this.draggedPiece = null;
        this.previewPos = null;
        this.render();
    }
    
    handleMouseLeave(e) {
        this.isDragging = false;
        this.draggedPiece = null;
        this.previewPos = null;
        this.render();
    }
    
    handleTouchStart(e) {
        e.preventDefault();
        const touch = e.touches[0];
        this.handleMouseDown({ clientX: touch.clientX, clientY: touch.clientY });
    }
    
    handleTouchMove(e) {
        e.preventDefault();
        const touch = e.touches[0];
        this.handleMouseMove({ clientX: touch.clientX, clientY: touch.clientY });
    }
    
    handleTouchEnd(e) {
        e.preventDefault();
        this.handleMouseUp({});
    }
    
    render() {
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
        
        // Draw grid
        this.drawGrid();
        
        // Draw preview if dragging
        if (this.previewPos && this.draggedPiece) {
            this.drawPreview(this.draggedPiece, this.previewPos.x, this.previewPos.y);
        }
        
        // Draw available pieces
        this.drawAvailablePieces();
    }
    
    drawGrid() {
        // Background
        this.ctx.fillStyle = this.colors.grid;
        this.ctx.fillRect(0, 0, this.gridSize * this.cellSize, this.gridSize * this.cellSize);
        
        // Grid lines
        this.ctx.strokeStyle = this.colors.gridLine;
        this.ctx.lineWidth = 1;
        
        for (let i = 0; i <= this.gridSize; i++) {
            // Vertical
            this.ctx.beginPath();
            this.ctx.moveTo(i * this.cellSize, 0);
            this.ctx.lineTo(i * this.cellSize, this.gridSize * this.cellSize);
            this.ctx.stroke();
            
            // Horizontal
            this.ctx.beginPath();
            this.ctx.moveTo(0, i * this.cellSize);
            this.ctx.lineTo(this.gridSize * this.cellSize, i * this.cellSize);
            this.ctx.stroke();
        }
        
        // Draw placed blocks
        for (let y = 0; y < this.gridSize; y++) {
            for (let x = 0; x < this.gridSize; x++) {
                if (this.grid[y][x]) {
                    this.drawBlock(x, y, this.colors.block);
                }
            }
        }
    }
    
    drawBlock(gridX, gridY, color) {
        const x = gridX * this.cellSize;
        const y = gridY * this.cellSize;
        const padding = 4;
        
        this.ctx.fillStyle = color;
        this.ctx.fillRect(
            x + padding,
            y + padding,
            this.cellSize - padding * 2,
            this.cellSize - padding * 2
        );
        
        // Add shine effect
        const gradient = this.ctx.createLinearGradient(x, y, x, y + this.cellSize);
        gradient.addColorStop(0, 'rgba(255, 255, 255, 0.3)');
        gradient.addColorStop(1, 'rgba(0, 0, 0, 0.2)');
        
        this.ctx.fillStyle = gradient;
        this.ctx.fillRect(
            x + padding,
            y + padding,
            this.cellSize - padding * 2,
            this.cellSize - padding * 2
        );
    }
    
    drawPreview(piece, gridX, gridY) {
        const canPlace = this.canPlacePiece(piece, gridX, gridY);
        const color = canPlace ? this.colors.piecePreview : 'rgba(239, 68, 68, 0.5)';
        
        const cells = piece.getCells();
        for (const cell of cells) {
            this.drawBlock(gridX + cell.x, gridY + cell.y, color);
        }
    }
    
    drawAvailablePieces() {
        const startY = this.gridSize * this.cellSize + 40;
        const pieceSize = 30;
        
        for (let i = 0; i < this.availablePieces.length; i++) {
            const piece = this.availablePieces[i];
            const startX = 20 + i * 140;
            
            // Background
            this.ctx.fillStyle = 'rgba(255, 255, 255, 0.1)';
            this.ctx.fillRect(startX - 10, startY - 10, 120, 100);
            
            // Draw piece
            const cells = piece.getCells();
            for (const cell of cells) {
                const x = startX + cell.x * pieceSize;
                const y = startY + cell.y * pieceSize;
                
                this.ctx.fillStyle = this.colors.piece;
                this.ctx.fillRect(x, y, pieceSize - 2, pieceSize - 2);
            }
        }
    }
    
    updateUI() {
        document.getElementById('scoreDisplay').textContent = this.score;
        document.getElementById('comboDisplay').textContent = this.currentCombo;
        document.getElementById('linesDisplay').textContent = this.linesCleared;
    }
    
    async onGameOver() {
        const duration = Date.now() - this.startTime;
        
        // Save to offline storage
        await saveOfflineGame({
            score: this.score,
            seed: this.seed,
            moves: this.moves,
            duration_ms: duration,
            timestamp: Date.now(),
            combo_max: this.comboMax,
            lines_cleared: this.linesCleared
        });
        
        // Submit to server if online and has session
        if (this.sessionToken) {
            try {
                const response = await fetch('/api/submit-score', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': getCookie('csrftoken')
                    },
                    body: JSON.stringify({
                        session_token: this.sessionToken,
                        seed: this.seed,
                        moves: this.moves,
                        final_score: this.score,
                        duration_ms: duration
                    })
                });
                
                const data = await response.json();
                
                if (data.success) {
                    showGameOverModal(this.score, this.comboMax, this.linesCleared, data.rank);
                } else {
                    console.error('Score submission failed:', data.error);
                    showGameOverModal(this.score, this.comboMax, this.linesCleared);
                }
            } catch (error) {
                console.error('Error submitting score:', error);
                showGameOverModal(this.score, this.comboMax, this.linesCleared);
            }
        } else {
            showGameOverModal(this.score, this.comboMax, this.linesCleared);
        }
    }
}

// Offline storage using IndexedDB
let db;

function initDB() {
    return new Promise((resolve, reject) => {
        const request = indexedDB.open('BlockBlastDB', 1);
        
        request.onerror = () => reject(request.error);
        request.onsuccess = () => {
            db = request.result;
            resolve(db);
        };
        
        request.onupgradeneeded = (event) => {
            const db = event.target.result;
            
            if (!db.objectStoreNames.contains('games')) {
                const store = db.createObjectStore('games', { keyPath: 'id', autoIncrement: true });
                store.createIndex('timestamp', 'timestamp', { unique: false });
                store.createIndex('score', 'score', { unique: false });
            }
            
            if (!db.objectStoreNames.contains('settings')) {
                db.createObjectStore('settings', { keyPath: 'key' });
            }
        };
    });
}

async function saveOfflineGame(gameData) {
    if (!db) await initDB();
    
    return new Promise((resolve, reject) => {
        const transaction = db.transaction(['games'], 'readwrite');
        const store = transaction.objectStore('games');
        
        // Add signature
        const movesHash = hashString(JSON.stringify(gameData.moves));
        const signature = hashString(`${gameData.seed}${movesHash}${gameData.score}${getDeviceSalt()}`);
        
        const data = {
            ...gameData,
            signature,
            moves_hash: movesHash
        };
        
        const request = store.add(data);
        request.onsuccess = () => resolve(request.result);
        request.onerror = () => reject(request.error);
    });
}

function getDeviceSalt() {
    let salt = localStorage.getItem('device_salt');
    if (!salt) {
        salt = Math.random().toString(36).substring(2) + Date.now().toString(36);
        localStorage.setItem('device_salt', salt);
    }
    return salt;
}

function hashString(str) {
    let hash = 0;
    for (let i = 0; i < str.length; i++) {
        const char = str.charCodeAt(i);
        hash = ((hash << 5) - hash) + char;
        hash = hash & hash;
    }
    return hash.toString(36);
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

// Global game instance
let game;

async function startNewGame(seed = null, sessionToken = null) {
    const canvas = document.getElementById('gameCanvas');
    
    // If no seed provided, request from server
    if (!seed) {
        try {
            const response = await fetch('/api/start-game', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCookie('csrftoken')
                }
            });
            
            const data = await response.json();
            seed = data.seed;
            sessionToken = data.session_token;
        } catch (error) {
            console.error('Error starting game:', error);
            // Fall back to offline mode
            seed = Date.now();
        }
    }
    
    game = new BlockBlastGame(canvas, seed);
    game.sessionToken = sessionToken;
    
    closeModal('gameOverModal');
}

// Initialize on load
window.addEventListener('load', async () => {
    await initDB();
    await checkAuth();
    await loadLeaderboard();
    startNewGame();
});
