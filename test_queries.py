import os
import django
import traceback

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mizo_bdt.settings')
django.setup()

from diary.models import Trigger
from cbt.models import UserCBTProgress
from django.db.models import Count, Avg
from django.db.models.functions import TruncDate
from django.contrib.auth import get_user_model

User = get_user_model()

def test_queries():
    user = User.objects.first()
    if not user:
        print("No user found")
        return

    print(f"Testing queries for user: {user.username}")

    try:
        print("Testing source_stats...")
        source_stats = list(Trigger.objects.filter(user=user).values('sound_source').annotate(count=Count('id')).order_by('-count')[:5])
        print(f"source_stats success: {source_stats}")
    except Exception:
        print("source_stats failed:")
        traceback.print_exc()

    try:
        print("Testing date_stats (refactored)...")
        all_triggers = Trigger.objects.filter(user=user).order_by('timestamp')
        date_counts = {}
        for t in all_triggers:
            d = t.timestamp.date()
            date_counts[d] = date_counts.get(d, 0) + 1
        
        date_stats = [{'date': d, 'count': c} for d, c in sorted(date_counts.items())]
        print(f"date_stats success: {date_stats}")
    except Exception:
        print("date_stats failed:")
        traceback.print_exc()

    try:
        print("Testing total_triggers...")
        total_triggers = Trigger.objects.filter(user=user).count()
        print(f"total_triggers success: {total_triggers}")
    except Exception:
        print("total_triggers failed:")
        traceback.print_exc()

    try:
        print("Testing avg_intensity (refactored)...")
        all_triggers = Trigger.objects.filter(user=user)
        intensities = [t.intensity for t in all_triggers if t.intensity is not None]
        avg_intensity = sum(intensities) / len(intensities) if intensities else 0
        print(f"avg_intensity success: {avg_intensity}")
    except Exception:
        print("avg_intensity failed:")
        traceback.print_exc()

    try:
        print("Testing completed_exercises (final fallback)...")
        completed_exercises = len([p for p in UserCBTProgress.objects.filter(user=user) if p.completed])
        print(f"completed_exercises success: {completed_exercises}")
    except Exception:
        print("completed_exercises failed:")
        traceback.print_exc()

if __name__ == "__main__":
    test_queries()
