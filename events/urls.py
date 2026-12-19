from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import CategoryListCreateView, EventViewSet

router = DefaultRouter()
router.register('events', EventViewSet, basename='event')

urlpatterns = [
    path('categories/', CategoryListCreateView.as_view(), name='category-list'),
    path('', include(router.urls)),
]
