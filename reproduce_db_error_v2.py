import os
import django
from django.conf import settings

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mizo_bdt.settings')
django.setup()

from django.contrib.auth import authenticate, get_user_model

User = get_user_model()

print("Attempting to authenticate user 'admin'...")
try:
    # Assuming 'admin' exists from previous output. 
    # Use a dummy password to trigger the query at least.
    # If you know the password, put it here, otherwise this just tests the query part.
    user = authenticate(username='tolgaolgun47', password='wrongpassword') 
    # Note: user might be None, but we want to see if it Crashes.
    
    print(f"Authentication result: {user}")
    
    print("Attempting to get user by username...")
    u = User.objects.get(username='tolgaolgun47')
    print(f"User found: {u}")

except Exception as e:
    print("Caught exception during auth/get!")
    import traceback
    traceback.print_exc()
