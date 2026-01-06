from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    is_patient = models.BooleanField(default=True)
    is_therapist = models.BooleanField(default=False)
    
    def __str__(self):
        return self.username
