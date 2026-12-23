from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AbaPersonalizadaViewSet, SetorViewSet, AtividadeViewSet, IntegranteViewSet, EventoViewSet, MeAPIView, UsuarioViewSet

router = DefaultRouter()
router.register(r'setores', SetorViewSet)
router.register(r'atividades', AtividadeViewSet)
router.register(r'integrantes', IntegranteViewSet)
router.register(r'eventos', EventoViewSet)
router.register(r'abas', AbaPersonalizadaViewSet, basename='aba')
router.register(r'usuarios', UsuarioViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('me/', MeAPIView.as_view(), name='api-me'),
]