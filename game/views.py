from django.shortcuts import render
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.models import User
from django.db.models import Q, Count
from django.utils import timezone
from django.core.cache import cache
from rest_framework import status
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle, AnonRateThrottle
from django_ratelimit.decorators import ratelimit
from datetime import datetime, timedelta
import hashlib
import json

from .models import (GameSession, Score, PlayerStats, Achievement, 
                     PlayerAchievement, DailyChallenge, GameReplay)
from .serializers import (ScoreSerializer, PlayerStatsSerializer, 
                         LeaderboardEntrySerializer, AchievementSerializer,
                         PlayerAchievementSerializer, DailyChallengeSerializer)
from .engine import validate_game


def index(request):
    """Render main game page"""
    return render(request, 'game/game.html')


class SubmitScoreThrottle(UserRateThrottle):
    rate = '10/min'


def get_client_ip(request):
    """Get client IP address"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


@api_view(['POST'])
def start_game(request):
    """
    Start a new game session.
    Returns seed and session token for anti-cheat.
    """
    user = request.user if request.user.is_authenticated else None
    ip_address = get_client_ip(request)
    
    # Create session
    session = GameSession.create_session(user=user, ip_address=ip_address)
    
    return Response({
        'seed': session.seed,
        'session_token': session.session_token,
        'expires_at': session.expires_at.isoformat()
    })


@api_view(['POST'])
@throttle_classes([SubmitScoreThrottle])
@ratelimit(key='ip', rate='3/m', method='POST')
def submit_score(request):
    """
    Submit and validate game score.
    Server replays the game to verify.
    """
    session_token = request.data.get('session_token')
    seed = request.data.get('seed')
    moves = request.data.get('moves', [])
    final_score = request.data.get('final_score')
    duration_ms = request.data.get('duration_ms')
    
    # Validate input
    if not all([session_token, seed is not None, moves, 
                final_score is not None, duration_ms]):
        return Response(
            {'error': 'Missing required fields'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Get session
    try:
        session = GameSession.objects.get(session_token=session_token)
    except GameSession.DoesNotExist:
        return Response(
            {'error': 'Invalid session token'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Check session validity
    if not session.is_valid():
        return Response(
            {'error': 'Session expired or already used'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Check seed matches
    if session.seed != seed:
        return Response(
            {'error': 'Seed mismatch'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Check user matches (if logged in)
    if request.user.is_authenticated and session.user != request.user:
        return Response(
            {'error': 'User mismatch'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Validate game by replay
    is_valid, result = validate_game(seed, moves, final_score, duration_ms)
    
    if not is_valid:
        session.mark_used()  # Prevent reuse
        return Response(
            {'error': 'Invalid game', 'details': result},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Mark session as used
    session.mark_used()
    
    # Save score
    score = Score.objects.create(
        user=request.user if request.user.is_authenticated else None,
        score=final_score,
        seed=seed,
        moves_count=result['moves_count'],
        duration_ms=duration_ms,
        combo_max=result['combo_max'],
        lines_cleared=result['lines_cleared'],
        is_verified=True,
        ip_address=get_client_ip(request)
    )
    
    # Update player stats if logged in
    if request.user.is_authenticated:
        stats, created = PlayerStats.objects.get_or_create(user=request.user)
        stats.update_with_score(score)
        
        # Check achievements
        check_and_unlock_achievements(request.user, stats)
        
        # Save replay for high scores
        if final_score >= 1000:
            GameReplay.objects.create(
                score=score,
                moves_data=moves
            )
    
    serializer = ScoreSerializer(score)
    return Response({
        'success': True,
        'score': serializer.data,
        'rank': get_user_rank(score)
    })


@api_view(['POST'])
def submit_offline_game(request):
    """
    Submit offline game for verification.
    Replays the game server-side.
    """
    if not request.user.is_authenticated:
        return Response(
            {'error': 'Must be logged in'},
            status=status.HTTP_401_UNAUTHORIZED
        )
    
    seed = request.data.get('seed')
    moves = request.data.get('moves', [])
    score_value = request.data.get('score')
    duration_ms = request.data.get('duration_ms')
    timestamp = request.data.get('timestamp')
    signature = request.data.get('signature')
    
    if not all([seed is not None, moves, score_value is not None, duration_ms]):
        return Response(
            {'error': 'Missing required fields'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Validate game by replay
    is_valid, result = validate_game(seed, moves, score_value, duration_ms)
    
    if not is_valid:
        return Response(
            {'error': 'Invalid game', 'details': result},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Save score
    score = Score.objects.create(
        user=request.user,
        score=score_value,
        seed=seed,
        moves_count=result['moves_count'],
        duration_ms=duration_ms,
        combo_max=result['combo_max'],
        lines_cleared=result['lines_cleared'],
        is_verified=True,
        ip_address=get_client_ip(request)
    )
    
    # Update stats
    stats, created = PlayerStats.objects.get_or_create(user=request.user)
    stats.update_with_score(score)
    check_and_unlock_achievements(request.user, stats)
    
    serializer = ScoreSerializer(score)
    return Response({
        'success': True,
        'score': serializer.data
    })


@api_view(['GET'])
def leaderboard(request):
    """
    Get leaderboard.
    Query params: type (global, daily, weekly), limit
    """
    board_type = request.query_params.get('type', 'global')
    limit = int(request.query_params.get('limit', 100))
    
    cache_key = f'leaderboard_{board_type}_{limit}'
    cached_data = cache.get(cache_key)
    
    if cached_data:
        return Response(cached_data)
    
    # Build query
    queryset = Score.objects.filter(is_verified=True)
    
    if board_type == 'daily':
        today = timezone.now().date()
        queryset = queryset.filter(created_at__date=today)
    elif board_type == 'weekly':
        week_ago = timezone.now() - timedelta(days=7)
        queryset = queryset.filter(created_at__gte=week_ago)
    
    # Get top scores per user
    scores = queryset.order_by('user', '-score').distinct('user')[:limit]
    
    # Add ranks
    leaderboard_data = []
    for idx, score in enumerate(scores, 1):
        leaderboard_data.append({
            'rank': idx,
            'username': score.user.username if score.user else 'Anonymous',
            'score': score.score,
            'combo_max': score.combo_max,
            'lines_cleared': score.lines_cleared,
            'created_at': score.created_at
        })
    
    serializer = LeaderboardEntrySerializer(leaderboard_data, many=True)
    
    # Cache for 5 minutes
    cache.set(cache_key, serializer.data, 300)
    
    return Response(serializer.data)


@api_view(['GET'])
def player_profile(request, username=None):
    """Get player profile and stats"""
    if username:
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            return Response(
                {'error': 'User not found'},
                status=status.HTTP_404_NOT_FOUND
            )
    else:
        if not request.user.is_authenticated:
            return Response(
                {'error': 'Not authenticated'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        user = request.user
    
    # Get stats
    try:
        stats = PlayerStats.objects.get(user=user)
        stats_data = PlayerStatsSerializer(stats).data
    except PlayerStats.DoesNotExist:
        stats_data = {
            'username': user.username,
            'total_games': 0,
            'best_score': 0,
            'total_score': 0,
            'average_score': 0,
            'highest_combo': 0,
            'total_lines_cleared': 0
        }
    
    # Get achievements
    achievements = PlayerAchievement.objects.filter(user=user)
    achievements_data = PlayerAchievementSerializer(achievements, many=True).data
    
    # Get rank
    rank = get_global_rank(user)
    
    return Response({
        'stats': stats_data,
        'achievements': achievements_data,
        'rank': rank
    })


@api_view(['GET'])
def daily_challenge(request):
    """Get today's daily challenge"""
    challenge = DailyChallenge.get_or_create_today()
    serializer = DailyChallengeSerializer(challenge)
    
    # Get leaderboard for today's challenge
    scores = Score.objects.filter(
        is_daily_challenge=True,
        seed=challenge.seed,
        is_verified=True
    ).order_by('-score')[:100]
    
    leaderboard_data = []
    for idx, score in enumerate(scores, 1):
        leaderboard_data.append({
            'rank': idx,
            'username': score.user.username if score.user else 'Anonymous',
            'score': score.score,
            'combo_max': score.combo_max,
            'lines_cleared': score.lines_cleared,
            'created_at': score.created_at
        })
    
    return Response({
        'challenge': serializer.data,
        'leaderboard': leaderboard_data
    })


@api_view(['GET'])
def replay_data(request, score_id):
    """Get replay data for a score"""
    try:
        replay = GameReplay.objects.get(score_id=score_id)
        replay.view_count += 1
        replay.save()
        
        return Response({
            'seed': replay.score.seed,
            'moves': replay.moves_data,
            'score': replay.score.score,
            'username': replay.score.user.username if replay.score.user else 'Anonymous'
        })
    except GameReplay.DoesNotExist:
        return Response(
            {'error': 'Replay not found'},
            status=status.HTTP_404_NOT_FOUND
        )


@api_view(['POST'])
def register(request):
    """Register new user"""
    username = request.data.get('username')
    password = request.data.get('password')
    
    if not username or not password:
        return Response(
            {'error': 'Username and password required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    if User.objects.filter(username=username).exists():
        return Response(
            {'error': 'Username already exists'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    user = User.objects.create_user(username=username, password=password)
    login(request, user)
    
    # Create stats
    PlayerStats.objects.create(user=user)
    
    return Response({'success': True, 'username': username})


@api_view(['POST'])
def login_view(request):
    """Login user"""
    username = request.data.get('username')
    password = request.data.get('password')
    
    user = authenticate(username=username, password=password)
    if user:
        login(request, user)
        return Response({'success': True, 'username': username})
    
    return Response(
        {'error': 'Invalid credentials'},
        status=status.HTTP_401_UNAUTHORIZED
    )


@api_view(['POST'])
def logout_view(request):
    """Logout user"""
    logout(request)
    return Response({'success': True})


@api_view(['GET'])
def current_user(request):
    """Get current authenticated user"""
    if request.user.is_authenticated:
        return Response({
            'username': request.user.username,
            'id': request.user.id
        })
    return Response({'username': None})


# Helper functions

def get_user_rank(score):
    """Get user's rank for a specific score"""
    higher_scores = Score.objects.filter(
        is_verified=True,
        score__gt=score.score
    ).values('user').distinct().count()
    return higher_scores + 1


def get_global_rank(user):
    """Get user's global rank"""
    try:
        stats = PlayerStats.objects.get(user=user)
        higher = PlayerStats.objects.filter(best_score__gt=stats.best_score).count()
        return higher + 1
    except PlayerStats.DoesNotExist:
        return None


def check_and_unlock_achievements(user, stats):
    """Check and unlock achievements for user"""
    # Get all achievements
    achievements = Achievement.objects.all()
    
    for achievement in achievements:
        # Check if already unlocked
        if PlayerAchievement.objects.filter(user=user, achievement=achievement).exists():
            continue
        
        # Check threshold
        unlocked = False
        if achievement.achievement_type == 'score':
            unlocked = stats.best_score >= achievement.threshold
        elif achievement.achievement_type == 'combo':
            unlocked = stats.highest_combo >= achievement.threshold
        elif achievement.achievement_type == 'games':
            unlocked = stats.total_games >= achievement.threshold
        elif achievement.achievement_type == 'lines':
            unlocked = stats.total_lines_cleared >= achievement.threshold
        
        if unlocked:
            PlayerAchievement.objects.create(user=user, achievement=achievement)
