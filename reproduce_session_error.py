import os
import django
from django.conf import settings

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mizo_bdt.settings')
django.setup()

from django.contrib.sessions.models import Session
from django.utils import timezone

print("Attempting to create a session...")
try:
    s = Session(session_key='test_session_key_123', expire_date=timezone.now(), session_data='abc')
    s.save()
    print("Session created successfully.")
    
    # Try reading it back
    s_fetched = Session.objects.get(session_key='test_session_key_123')
    print(f"Session fetched: {s_fetched}")
    
    # Cleanup
    s_fetched.delete()
    print("Session deleted.")

except Exception as e:
    print("Caught exception during Session op!")
    import traceback
    traceback.print_exc()
