from django.utils import timezone
from rest_framework import serializers

from accounts.serializers import UserSerializer

from .models import Category, Event


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'slug']


class EventSerializer(serializers.ModelSerializer):
    # Nested objects when reading, a plain category id when writing
    category = CategorySerializer(read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), source='category', write_only=True
    )
    organizer = UserSerializer(read_only=True)
    attendee_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Event
        fields = [
            'id', 'title', 'description', 'category', 'category_id', 'organizer', 'location',
            'start_date', 'price', 'max_capacity', 'attendee_count', 'is_active', 'created_at',
        ]

    def validate_start_date(self, value):
        # Only check a new date, so an old event can still be edited
        changed = self.instance is None or self.instance.start_date != value
        if changed and value < timezone.now():
            raise serializers.ValidationError('The start date must be in the future.')
        return value


class EventFilterSerializer(serializers.Serializer):
    """Checks the filters in the URL, so ?max_price=abc returns 400."""

    category = serializers.SlugField(required=False)
    min_price = serializers.DecimalField(max_digits=8, decimal_places=2, required=False)
    max_price = serializers.DecimalField(max_digits=8, decimal_places=2, required=False)
    search = serializers.CharField(required=False)
