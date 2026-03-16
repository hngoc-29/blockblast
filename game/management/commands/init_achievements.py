from django.core.management.base import BaseCommand
from game.models import Achievement


class Command(BaseCommand):
    help = 'Initialize default achievements'

    def handle(self, *args, **options):
        achievements = [
            # Score milestones
            {
                'code': 'score_100',
                'name': 'Getting Started',
                'description': 'Score 100 points',
                'achievement_type': 'score',
                'threshold': 100,
                'icon': '🎯'
            },
            {
                'code': 'score_500',
                'name': 'Rising Star',
                'description': 'Score 500 points',
                'achievement_type': 'score',
                'threshold': 500,
                'icon': '⭐'
            },
            {
                'code': 'score_1000',
                'name': 'Master Player',
                'description': 'Score 1000 points',
                'achievement_type': 'score',
                'threshold': 1000,
                'icon': '🏆'
            },
            {
                'code': 'score_2500',
                'name': 'Elite Champion',
                'description': 'Score 2500 points',
                'achievement_type': 'score',
                'threshold': 2500,
                'icon': '👑'
            },
            {
                'code': 'score_5000',
                'name': 'Legend',
                'description': 'Score 5000 points',
                'achievement_type': 'score',
                'threshold': 5000,
                'icon': '💎'
            },
            
            # Combo milestones
            {
                'code': 'combo_5',
                'name': 'Combo Starter',
                'description': 'Achieve a 5x combo',
                'achievement_type': 'combo',
                'threshold': 5,
                'icon': '🔥'
            },
            {
                'code': 'combo_10',
                'name': 'Combo Master',
                'description': 'Achieve a 10x combo',
                'achievement_type': 'combo',
                'threshold': 10,
                'icon': '💥'
            },
            {
                'code': 'combo_15',
                'name': 'Combo God',
                'description': 'Achieve a 15x combo',
                'achievement_type': 'combo',
                'threshold': 15,
                'icon': '⚡'
            },
            
            # Games played
            {
                'code': 'games_10',
                'name': 'Dedicated',
                'description': 'Play 10 games',
                'achievement_type': 'games',
                'threshold': 10,
                'icon': '🎮'
            },
            {
                'code': 'games_50',
                'name': 'Committed',
                'description': 'Play 50 games',
                'achievement_type': 'games',
                'threshold': 50,
                'icon': '🎯'
            },
            {
                'code': 'games_100',
                'name': 'Addicted',
                'description': 'Play 100 games',
                'achievement_type': 'games',
                'threshold': 100,
                'icon': '🔥'
            },
            
            # Lines cleared
            {
                'code': 'lines_50',
                'name': 'Line Clearer',
                'description': 'Clear 50 total lines',
                'achievement_type': 'lines',
                'threshold': 50,
                'icon': '📊'
            },
            {
                'code': 'lines_200',
                'name': 'Line Master',
                'description': 'Clear 200 total lines',
                'achievement_type': 'lines',
                'threshold': 200,
                'icon': '📈'
            },
            {
                'code': 'lines_500',
                'name': 'Line Legend',
                'description': 'Clear 500 total lines',
                'achievement_type': 'lines',
                'threshold': 500,
                'icon': '💯'
            },
        ]
        
        created_count = 0
        for ach_data in achievements:
            achievement, created = Achievement.objects.get_or_create(
                code=ach_data['code'],
                defaults=ach_data
            )
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f"Created achievement: {achievement.name}")
                )
        
        self.stdout.write(
            self.style.SUCCESS(f'Successfully initialized {created_count} new achievements')
        )
