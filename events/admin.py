from django.contrib import admin

from .models import Category, Event, Registration


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug']
    prepopulated_fields = {'slug': ['name']}


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ['title', 'category', 'organizer', 'start_date', 'price', 'max_capacity', 'is_active']
    list_filter = ['is_active', 'category']
    list_select_related = ['category', 'organizer']
    search_fields = ['title']


admin.site.register(Registration)
