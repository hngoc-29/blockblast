from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import secrets
import hashlib


class GameSession(models.Model):
    """Active game session with anti-cheat token"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    session_token = models.CharField(max_length=64, unique=True, db_index=True)
    seed = models.BigIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    
    class Meta:
        db_table = 'game_sessions'
        indexes = [
            models.Index(fields=['session_token', 'is_used']),
            models.Index(fields=['user', 'created_at']),
        ]
    
    @classmethod
    def create_session(cls, user=None, ip_address=None):
        """Create a new game session"""
        session_token = secrets.token_urlsafe(48)
        seed = secrets.randbits(32)
        expires_at = timezone.now() + timezone.timedelta(seconds=600)  # 10 minutes
        
        return cls.objects.create(
            user=user,
            session_token=session_token,
            seed=seed,
            expires_at=expires_at,
            ip_address=ip_address
        )
    
    def is_valid(self):
        """Check if session is still valid"""
        return not self.is_used and timezone.now() < self.expires_at
    
    def mark_used(self):
        """Mark session as used"""
        self.is_used = True
        self.save()


class Score(models.Model):
    """Player scores with metadata"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    score = models.IntegerField()
    seed = models.BigIntegerField()
    moves_count = models.IntegerField()
    duration_ms = models.IntegerField()
    combo_max = models.IntegerField(default=0)
    lines_cleared = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    is_verified = models.BooleanField(default=False)
    is_daily_challenge = models.BooleanField(default=False)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    
    class Meta:
        db_table = 'scores'
        indexes = [
            models.Index(fields=['-score', 'created_at']),
            models.Index(fields=['user', '-score']),
            models.Index(fields=['is_daily_challenge', '-score']),
            models.Index(fields=['created_at', '-score']),
        ]
        ordering = ['-score', '-created_at']
    
    def __str__(self):
        username = self.user.username if self.user else 'Anonymous'
        return f"{username} - {self.score}"


class PlayerStats(models.Model):
    """Aggregated player statistics"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='stats')
    total_games = models.IntegerField(default=0)
    best_score = models.IntegerField(default=0)
    total_score = models.BigIntegerField(default=0)
    highest_combo = models.IntegerField(default=0)
    total_lines_cleared = models.IntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'player_stats'
    
    @property
    def average_score(self):
        return self.total_score // self.total_games if self.total_games > 0 else 0
    
    def update_with_score(self, score_obj):
        """Update stats with new score"""
        self.total_games += 1
        self.total_score += score_obj.score
        self.best_score = max(self.best_score, score_obj.score)
        self.highest_combo = max(self.highest_combo, score_obj.combo_max)
        self.total_lines_cleared += score_obj.lines_cleared
        self.save()


class Achievement(models.Model):
    """Achievement definitions"""
    ACHIEVEMENT_TYPES = [
        ('score', 'Score Milestone'),
        ('combo', 'Combo Milestone'),
        ('games', 'Games Played'),
        ('lines', 'Lines Cleared'),
    ]
    
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField()
    achievement_type = models.CharField(max_length=20, choices=ACHIEVEMENT_TYPES)
    threshold = models.IntegerField()
    icon = models.CharField(max_length=50, default='🏆')
    
    class Meta:
        db_table = 'achievements'
    
    def __str__(self):
        return self.name


class PlayerAchievement(models.Model):
    """Player unlocked achievements"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='achievements')
    achievement = models.ForeignKey(Achievement, on_delete=models.CASCADE)
    unlocked_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'player_achievements'
        unique_together = ['user', 'achievement']
        ordering = ['-unlocked_at']


class DailyChallenge(models.Model):
    """Daily challenge configuration"""
    date = models.DateField(unique=True)
    seed = models.BigIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'daily_challenges'
        ordering = ['-date']
    
    @classmethod
    def get_or_create_today(cls):
        """Get or create today's challenge"""
        today = timezone.now().date()
        challenge, created = cls.objects.get_or_create(
            date=today,
            defaults={'seed': secrets.randbits(32)}
        )
        return challenge


class GameReplay(models.Model):
    """Stored game replays for viewing"""
    score = models.OneToOneField(Score, on_delete=models.CASCADE, related_name='replay')
    moves_data = models.JSONField()  # Stores the full moves array
    created_at = models.DateTimeField(auto_now_add=True)
    view_count = models.IntegerField(default=0)
    
    class Meta:
        db_table = 'game_replays'
        ordering = ['-created_at']
