from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import TripViewSet, ParticipantViewSet, ExpenseViewSet, AuthView

router = DefaultRouter()
router.register(r'trips', TripViewSet, basename='trip')
router.register(r'participants', ParticipantViewSet)
router.register(r'expenses', ExpenseViewSet)

urlpatterns = [
    path('auth/', AuthView.as_view(), name='auth'),
    path('', include(router.urls)),
]