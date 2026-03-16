from django.contrib import admin
from .models import (GameSession, Score, PlayerStats, Achievement, 
                     PlayerAchievement, DailyChallenge, GameReplay)


@admin.register(GameSession)
class GameSessionAdmin(admin.ModelAdmin):
    list_display = ['session_token', 'user', 'seed', 'created_at', 'expires_at', 'is_used']
    list_filter = ['is_used', 'created_at']
    search_fields = ['session_token', 'user__username']


@admin.register(Score)
class ScoreAdmin(admin.ModelAdmin):
    list_display = ['user', 'score', 'combo_max', 'lines_cleared', 'is_verified', 'created_at']
    list_filter = ['is_verified', 'is_daily_challenge', 'created_at']
    search_fields = ['user__username']
    ordering = ['-score']


@admin.register(PlayerStats)
class PlayerStatsAdmin(admin.ModelAdmin):
    list_display = ['user', 'total_games', 'best_score', 'highest_combo', 'updated_at']
    search_fields = ['user__username']
    ordering = ['-best_score']


@admin.register(Achievement)
class AchievementAdmin(admin.ModelAdmin):
    list_display = ['name', 'achievement_type', 'threshold', 'icon']
    list_filter = ['achievement_type']


@admin.register(PlayerAchievement)
class PlayerAchievementAdmin(admin.ModelAdmin):
    list_display = ['user', 'achievement', 'unlocked_at']
    list_filter = ['achievement', 'unlocked_at']
    search_fields = ['user__username']


@admin.register(DailyChallenge)
class DailyChallengeAdmin(admin.ModelAdmin):
    list_display = ['date', 'seed', 'created_at']
    ordering = ['-date']


@admin.register(GameReplay)
class GameReplayAdmin(admin.ModelAdmin):
    list_display = ['score', 'view_count', 'created_at']
    ordering = ['-created_at']
