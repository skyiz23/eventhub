from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response

from .models import Category, Event, Registration
from .permissions import IsOrganizerOrReadOnly
from .serializers import CategorySerializer, EventFilterSerializer, EventSerializer


class CategoryListCreateView(generics.ListCreateAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer


class EventViewSet(viewsets.ModelViewSet):
    """List, create, retrieve, update and delete events."""

    serializer_class = EventSerializer
    permission_classes = [IsAuthenticatedOrReadOnly, IsOrganizerOrReadOnly]

    def get_queryset(self):
        if self.action == 'list':
            # Counting drops the default ordering, and pagination needs a fixed order
            events = Event.objects.active().with_attendee_count().order_by('start_date', 'id')
            return self.apply_filters(events)
        # Organizers can still open and edit their own inactive events
        visible = Q(is_active=True)
        if self.request.user.is_authenticated:
            visible |= Q(organizer=self.request.user)
        return Event.objects.filter(visible).with_details().with_attendee_count()

    def apply_filters(self, queryset):
        params = EventFilterSerializer(data=self.request.query_params)
        params.is_valid(raise_exception=True)
        filters = params.validated_data
        if 'category' in filters:
            queryset = queryset.filter(category__slug=filters['category'])
        if 'min_price' in filters:
            queryset = queryset.filter(price__gte=filters['min_price'])
        if 'max_price' in filters:
            queryset = queryset.filter(price__lte=filters['max_price'])
        if 'search' in filters:
            queryset = queryset.filter(
                Q(title__icontains=filters['search']) | Q(description__icontains=filters['search'])
            )
        return queryset

    def perform_create(self, serializer):
        serializer.save(organizer=self.request.user)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def attend(self, request, pk=None):
        """Register the logged-in user for an event."""
        with transaction.atomic():
            # Lock the event so two people cannot take the last seat
            event = get_object_or_404(Event.objects.select_for_update(), pk=pk, is_active=True)
            if event.registrations.filter(user=request.user).exists():
                return Response({'detail': 'You are already registered.'}, status=status.HTTP_400_BAD_REQUEST)
            if event.registrations.count() >= event.max_capacity:
                return Response({'detail': 'This event is full.'}, status=status.HTTP_400_BAD_REQUEST)
            Registration.objects.create(event=event, user=request.user)
        return Response({'detail': 'You are registered.'}, status=status.HTTP_201_CREATED)
