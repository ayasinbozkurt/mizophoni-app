import os
import django
from django.conf import settings

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mizo_bdt.settings')
django.setup()

from django.contrib.auth import get_user_model
User = get_user_model()

print("Attempting to query users...")
try:
    users = list(User.objects.all()[:1])
    print(f"Successfully queried {len(users)} users.")
    if users:
        print(f"First user: {users[0]}")
except Exception as e:
    print("Caught exception!")
    import traceback
    traceback.print_exc()
