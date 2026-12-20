from rest_framework import viewsets
from .models import Setor, Atividade, Integrante, Evento
from .serializers import (
    SetorSerializer,
    AtividadeSerializer,
    IntegranteSerializer,
    EventoSerializer,
)


class SetorViewSet(viewsets.ModelViewSet):
    queryset = Setor.objects.all()
    serializer_class = SetorSerializer


class AtividadeViewSet(viewsets.ModelViewSet):
    queryset = Atividade.objects.prefetch_related('setores').all()
    serializer_class = AtividadeSerializer


class IntegranteViewSet(viewsets.ModelViewSet):
    queryset = Integrante.objects.select_related('anjo').prefetch_related('setores', 'atividades').all()
    serializer_class = IntegranteSerializer


class EventoViewSet(viewsets.ModelViewSet):
    queryset = Evento.objects.select_related('atividade').prefetch_related('presentes').all()
    serializer_class = EventoSerializer