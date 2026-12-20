from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import SetorViewSet, AtividadeViewSet, IntegranteViewSet, EventoViewSet

router = DefaultRouter()
router.register(r'setores', SetorViewSet)
router.register(r'atividades', AtividadeViewSet)
router.register(r'integrantes', IntegranteViewSet)
router.register(r'eventos', EventoViewSet)

urlpatterns = [
    path('', include(router.urls)),
]