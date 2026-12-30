from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AbaPersonalizadaViewSet,
    AtividadeViewSet,
    CargoViewSet,
    ConfigOrganizacaoAPIView,
    ConfigOrganizacaoPublicaAPIView,
    ConfigPlataformaAPIView,
    EventoViewSet,
    IntegranteViewSet,
    MeAPIView,
    OrganizacaoViewSet,
    SetorViewSet,
    UsuarioViewSet,
)

plataforma_router = DefaultRouter()
plataforma_router.register(r'organizacoes', OrganizacaoViewSet, basename='plataforma-organizacao')

org_router = DefaultRouter()
org_router.register(r'cargos', CargoViewSet, basename='org-cargo')
org_router.register(r'setores', SetorViewSet, basename='org-setor')
org_router.register(r'atividades', AtividadeViewSet, basename='org-atividade')
org_router.register(r'integrantes', IntegranteViewSet, basename='org-integrante')
org_router.register(r'eventos', EventoViewSet, basename='org-evento')
org_router.register(r'abas', AbaPersonalizadaViewSet, basename='org-aba')
org_router.register(r'usuarios', UsuarioViewSet, basename='org-usuario')

urlpatterns = [
    # Plataforma (landing page)
    path('plataforma/config/', ConfigPlataformaAPIView.as_view(), name='plataforma-config'),
    path('plataforma/', include(plataforma_router.urls)),

    # Rotas isoladas por organização
    path('org/<slug:org_slug>/me/', MeAPIView.as_view(), name='org-me'),
    path('org/<slug:org_slug>/config/publica/', ConfigOrganizacaoPublicaAPIView.as_view(), name='org-config-publica'),
    path('org/<slug:org_slug>/config/', ConfigOrganizacaoAPIView.as_view(), name='org-config'),
    path('org/<slug:org_slug>/', include(org_router.urls)),
]