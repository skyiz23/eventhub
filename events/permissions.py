from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsOrganizerOrReadOnly(BasePermission):
    """Anyone can read an event, only its organizer can change it."""

    message = 'Only the organizer can change this event.'

    def has_object_permission(self, request, view, obj):
        return request.method in SAFE_METHODS or obj.organizer_id == request.user.id
