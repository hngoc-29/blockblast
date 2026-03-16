from django.urls import path
from . import views

app_name = 'game'

urlpatterns = [
    # Main game page
    path('', views.index, name='index'),
    
    # Game API
    path('api/start-game', views.start_game, name='start_game'),
    path('api/submit-score', views.submit_score, name='submit_score'),
    path('api/submit-offline-game', views.submit_offline_game, name='submit_offline_game'),
    
    # Leaderboard
    path('api/leaderboard', views.leaderboard, name='leaderboard'),
    path('api/daily-challenge', views.daily_challenge, name='daily_challenge'),
    
    # Player
    path('api/profile', views.player_profile, name='player_profile'),
    path('api/profile/<str:username>', views.player_profile, name='player_profile_user'),
    
    # Replay
    path('api/replay/<int:score_id>', views.replay_data, name='replay_data'),
    
    # Auth
    path('api/register', views.register, name='register'),
    path('api/login', views.login_view, name='login'),
    path('api/logout', views.logout_view, name='logout'),
    path('api/current-user', views.current_user, name='current_user'),
]
