from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Score, PlayerStats, Achievement, PlayerAchievement, DailyChallenge


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'date_joined']


class ScoreSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True, default='Anonymous')
    
    class Meta:
        model = Score
        fields = ['id', 'username', 'score', 'combo_max', 'lines_cleared', 
                  'moves_count', 'duration_ms', 'created_at', 'is_daily_challenge']
        read_only_fields = ['id', 'username', 'created_at']


class PlayerStatsSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    average_score = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = PlayerStats
        fields = ['username', 'total_games', 'best_score', 'total_score', 
                  'average_score', 'highest_combo', 'total_lines_cleared']


class AchievementSerializer(serializers.ModelSerializer):
    class Meta:
        model = Achievement
        fields = ['id', 'code', 'name', 'description', 'achievement_type', 
                  'threshold', 'icon']


class PlayerAchievementSerializer(serializers.ModelSerializer):
    achievement = AchievementSerializer(read_only=True)
    
    class Meta:
        model = PlayerAchievement
        fields = ['achievement', 'unlocked_at']


class LeaderboardEntrySerializer(serializers.Serializer):
    rank = serializers.IntegerField()
    username = serializers.CharField()
    score = serializers.IntegerField()
    combo_max = serializers.IntegerField()
    lines_cleared = serializers.IntegerField()
    created_at = serializers.DateTimeField()


class DailyChallengeSerializer(serializers.ModelSerializer):
    class Meta:
        model = DailyChallenge
        fields = ['date', 'seed']
