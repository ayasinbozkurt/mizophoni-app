from django import forms
from .models import Story

class StoryForm(forms.ModelForm):
    class Meta:
        model = Story
        fields = ['title', 'body']
        # Exclude olsa bile bazen yetmeyebilir, aşağıda init ile kökten çözeceğiz.
        exclude = ['tags']
        
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control', 
                'placeholder': 'Hikayene bir başlık ver...',
                'style': 'border: 1px solid rgba(255,255,255,0.1); background: rgba(0,0,0,0.2); color: white; padding: 10px; border-radius: 8px; width: 100%;'
            }),
            'body': forms.Textarea(attrs={
                'class': 'form-control', 
                'placeholder': 'Neler yaşadığını anlat...',
                'rows': 5,
                'style': 'border: 1px solid rgba(255,255,255,0.1); background: rgba(0,0,0,0.2); color: white; padding: 10px; border-radius: 8px; width: 100%;'
            }),
        }

    def __init__(self, *args, **kwargs):
        super(StoryForm, self).__init__(*args, **kwargs)
        # BURASI GARANTİ YÖNTEMDİR:
        # Form oluşturulurken "tags" alanı yanlışlıkla gelmişse, onu listeden zorla siliyoruz.
        if 'tags' in self.fields:
            del self.fields['tags']