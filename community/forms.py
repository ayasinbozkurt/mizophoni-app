from django import forms
from .models import Story, Tag

class StoryForm(forms.ModelForm):
    tags = forms.ModelMultipleChoiceField(
        queryset=Tag.objects.all(),
        required=False,
        widget=forms.CheckboxSelectMultiple
    )

    class Meta:
        model = Story
        fields = ["title", "body", "tags"]
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "Kısa bir başlık (örn: Bugün dışarıda sakindim)"}),
            "body": forms.Textarea(attrs={"rows": 6, "placeholder": "Kişisel bilgi yazma. Ne zorladı, ne denedin, ne işe yaradı?"}),
        }
