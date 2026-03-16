from django.test import TestCase
from django.contrib.auth.models import User
from game.models import GameSession, Score, PlayerStats
from game.engine import validate_game, GameEngine, BlockPiece


class GameEngineTestCase(TestCase):
    """Test the game engine logic"""
    
    def test_piece_rotation(self):
        """Test piece rotation works correctly"""
        shape = [[1, 0], [1, 1]]
        piece = BlockPiece(shape, 0)
        
        rotated = piece.rotate(1)
        expected = [[1, 1], [1, 0]]
        self.assertEqual(rotated.shape, expected)
    
    def test_deterministic_random(self):
        """Test that same seed produces same blocks"""
        engine1 = GameEngine(12345)
        engine2 = GameEngine(12345)
        
        # Generate pieces should be identical
        pieces1 = [p.shape for p in engine1.available_pieces]
        pieces2 = [p.shape for p in engine2.available_pieces]
        
        self.assertEqual(pieces1, pieces2)
    
    def test_can_place_piece(self):
        """Test collision detection"""
        engine = GameEngine(12345)
        
        # Should be able to place on empty grid
        piece = engine.available_pieces[0]
        self.assertTrue(engine.can_place_piece(piece, 0, 0))
        
        # Place piece
        engine.place_piece(piece, 0, 0)
        
        # Should not be able to place in same location
        piece2 = engine.available_pieces[0]
        self.assertFalse(engine.can_place_piece(piece2, 0, 0))
    
    def test_line_clearing(self):
        """Test line clearing mechanism"""
        engine = GameEngine(12345)
        
        # Manually fill a row
        for x in range(8):
            engine.grid[0][x] = 1
        
        cleared = engine._check_and_clear_lines()
        self.assertEqual(cleared, 1)
        
        # Row should now be empty
        self.assertEqual(sum(engine.grid[0]), 0)
    
    def test_score_calculation(self):
        """Test score increases correctly"""
        engine = GameEngine(12345)
        initial_score = engine.score
        
        piece = engine.available_pieces[0]
        engine.place_piece(piece, 0, 0)
        
        # Score should increase
        self.assertGreater(engine.score, initial_score)


class AntiCheatTestCase(TestCase):
    """Test anti-cheat validation"""
    
    def test_valid_game_replay(self):
        """Test that valid game passes validation"""
        seed = 12345
        moves = [
            {'piece_id': 0, 'rotation': 0, 'x': 0, 'y': 0},
            {'piece_id': 1, 'rotation': 0, 'x': 2, 'y': 0},
        ]
        
        # Compute actual score
        engine = GameEngine(seed)
        for move in moves:
            engine.apply_move(move)
        
        # Validate
        is_valid, result = validate_game(seed, moves, engine.score, 15000)
        self.assertTrue(is_valid)
        self.assertEqual(result['score'], engine.score)
    
    def test_invalid_score_rejected(self):
        """Test that fake score is rejected"""
        seed = 12345
        moves = [
            {'piece_id': 0, 'rotation': 0, 'x': 0, 'y': 0},
        ]
        
        fake_score = 999999
        
        is_valid, result = validate_game(seed, moves, fake_score, 15000)
        self.assertFalse(is_valid)
    
    def test_duration_too_short_rejected(self):
        """Test that impossibly fast games are rejected"""
        seed = 12345
        moves = []
        
        is_valid, result = validate_game(seed, moves, 100, 5000)  # 5 seconds
        self.assertFalse(is_valid)
        self.assertIn('Duration too short', result['error'])
    
    def test_score_too_high_rejected(self):
        """Test that impossible scores are rejected"""
        seed = 12345
        moves = []
        
        is_valid, result = validate_game(seed, moves, 999999, 15000)
        self.assertFalse(is_valid)
        self.assertIn('Score too high', result['error'])


class GameSessionTestCase(TestCase):
    """Test game session management"""
    
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='test123')
    
    def test_create_session(self):
        """Test session creation"""
        session = GameSession.create_session(user=self.user)
        
        self.assertIsNotNone(session.session_token)
        self.assertIsNotNone(session.seed)
        self.assertIsNotNone(session.expires_at)
        self.assertFalse(session.is_used)
    
    def test_session_validity(self):
        """Test session validation"""
        session = GameSession.create_session(user=self.user)
        
        # Should be valid when created
        self.assertTrue(session.is_valid())
        
        # Should be invalid after marking as used
        session.mark_used()
        self.assertFalse(session.is_valid())
    
    def test_one_time_use(self):
        """Test that session can only be used once"""
        session = GameSession.create_session(user=self.user)
        
        self.assertTrue(session.is_valid())
        session.mark_used()
        self.assertFalse(session.is_valid())
        
        # Should remain invalid
        self.assertFalse(session.is_valid())


class PlayerStatsTestCase(TestCase):
    """Test player statistics"""
    
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='test123')
        self.stats = PlayerStats.objects.create(user=self.user)
    
    def test_update_stats_with_score(self):
        """Test stats update correctly"""
        score = Score.objects.create(
            user=self.user,
            score=500,
            seed=12345,
            moves_count=10,
            duration_ms=20000,
            combo_max=5,
            lines_cleared=3
        )
        
        initial_games = self.stats.total_games
        self.stats.update_with_score(score)
        
        self.assertEqual(self.stats.total_games, initial_games + 1)
        self.assertEqual(self.stats.best_score, 500)
        self.assertEqual(self.stats.highest_combo, 5)
        self.assertEqual(self.stats.total_lines_cleared, 3)
    
    def test_average_score_calculation(self):
        """Test average score is calculated correctly"""
        self.stats.total_games = 5
        self.stats.total_score = 2500
        self.stats.save()
        
        self.assertEqual(self.stats.average_score, 500)


class APIEndpointTestCase(TestCase):
    """Test API endpoints"""
    
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='test123')
    
    def test_start_game_endpoint(self):
        """Test starting a game"""
        response = self.client.post('/api/start-game')
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        
        self.assertIn('seed', data)
        self.assertIn('session_token', data)
        self.assertIn('expires_at', data)
    
    def test_submit_score_requires_valid_session(self):
        """Test that score submission requires valid session"""
        response = self.client.post('/api/submit-score', {
            'session_token': 'invalid-token',
            'seed': 12345,
            'moves': [],
            'final_score': 100,
            'duration_ms': 15000
        }, content_type='application/json')
        
        self.assertEqual(response.status_code, 400)
    
    def test_register_endpoint(self):
        """Test user registration"""
        response = self.client.post('/api/register', {
            'username': 'newuser',
            'password': 'password123'
        }, content_type='application/json')
        
        self.assertEqual(response.status_code, 200)
        self.assertTrue(User.objects.filter(username='newuser').exists())
    
    def test_login_endpoint(self):
        """Test user login"""
        response = self.client.post('/api/login', {
            'username': 'testuser',
            'password': 'test123'
        }, content_type='application/json')
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
    
    def test_leaderboard_endpoint(self):
        """Test leaderboard retrieval"""
        # Create some scores
        Score.objects.create(
            user=self.user,
            score=1000,
            seed=12345,
            moves_count=50,
            duration_ms=30000,
            is_verified=True
        )
        
        response = self.client.get('/api/leaderboard?type=global')
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIsInstance(data, list)
        if len(data) > 0:
            self.assertIn('rank', data[0])
            self.assertIn('username', data[0])
            self.assertIn('score', data[0])


class IntegrationTestCase(TestCase):
    """End-to-end integration tests"""
    
    def test_full_game_flow(self):
        """Test complete game flow from start to leaderboard"""
        # 1. Register user
        response = self.client.post('/api/register', {
            'username': 'player1',
            'password': 'pass123'
        }, content_type='application/json')
        self.assertEqual(response.status_code, 200)
        
        # 2. Start game
        response = self.client.post('/api/start-game')
        data = response.json()
        seed = data['seed']
        session_token = data['session_token']
        
        # 3. Play game (simulate valid moves)
        engine = GameEngine(seed)
        moves = []
        
        # Make a few valid moves
        for i in range(3):
            if engine.available_pieces:
                piece = engine.available_pieces[0]
                if engine.place_piece(piece, 0, i):
                    moves.append({
                        'piece_id': piece.pieceId,
                        'rotation': 0,
                        'x': 0,
                        'y': i
                    })
        
        # 4. Submit score
        response = self.client.post('/api/submit-score', {
            'session_token': session_token,
            'seed': seed,
            'moves': moves,
            'final_score': engine.score,
            'duration_ms': 20000
        }, content_type='application/json')
        
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertTrue(result['success'])
        
        # 5. Check leaderboard
        response = self.client.get('/api/leaderboard?type=global')
        data = response.json()
        
        self.assertTrue(len(data) > 0)
        self.assertEqual(data[0]['username'], 'player1')
        self.assertEqual(data[0]['score'], engine.score)
