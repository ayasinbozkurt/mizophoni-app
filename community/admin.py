from django.contrib import admin
from .models import Story, Tag

@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    search_fields = ("name", "slug")


@admin.register(Story)
class StoryAdmin(admin.ModelAdmin):
    list_display = ("title", "status", "anon_id", "created_at", "helpful_count")
    list_filter = ("status", "created_at")
    search_fields = ("title", "body", "anon_id")
    filter_horizontal = ("tags",)
