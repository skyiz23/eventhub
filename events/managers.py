from django.db import models
from django.db.models import Count, F, Q


class EventQuerySet(models.QuerySet):
    def with_details(self):
        """
        Fix the N+1 problem: select_related JOINs category and organizer, so a
        list of any length takes 1 query instead of 1 + 2 per event.
        """
        return self.select_related('category', 'organizer')

    def with_attendees(self):
        """Attendees are many-to-many, so they need prefetch_related (1 extra query)."""
        return self.prefetch_related('attendees')

    def with_attendee_count(self):
        """Count attendees in the database instead of loading them all."""
        return self.annotate(attendee_count=Count('attendees'))

    def active(self):
        return self.filter(is_active=True).with_details()

    def cheap_or_web_dev(self):
        """Price is less than $50.00 OR the category slug is 'web-dev'."""
        return self.filter(Q(price__lt=50) | Q(category__slug='web-dev'))

    def over_capacity(self):
        """Registered attendees exceed max_capacity. F() compares with a column of the same row."""
        return self.with_attendee_count().filter(attendee_count__gt=F('max_capacity'))
