import os
import django
from django.conf import settings

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mizo_bdt.settings')
django.setup()

from ai_service.services import AISuggestionService

def test_ai():
    print("Testing AI Chat Response...")
    message = "Mizofoni nedir?"
    response = AISuggestionService.get_chat_response(message)
    print(f"User: {message}")
    print(f"AI: {response}")
    
    print("\nTesting AI Suggestions...")
    trigger_data = {
        'sound_source': 'Sakız çiğneme',
        'intensity': 8,
        'emotional_response': 'Öfke ve kaçma isteği'
    }
    suggestions = AISuggestionService.get_suggestions(trigger_data)
    print(f"Trigger: {trigger_data}")
    print(f"Suggestions: {suggestions}")

if __name__ == "__main__":
    test_ai()
