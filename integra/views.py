from rest_framework import viewsets
from .models import Setor, Atividade, Integrante, Evento, AbaPersonalizada
from .serializers import (
    SetorSerializer,
    AtividadeSerializer,
    IntegranteSerializer,
    EventoSerializer,
    AbaPersonalizadaSerializer,
)

class AbaPersonalizadaViewSet(viewsets.ModelViewSet):
    queryset = AbaPersonalizada.objects.prefetch_related('setores_permitidos').all()
    serializer_class = AbaPersonalizadaSerializer
    search_fields = ['nome', 'descricao']
    ordering_fields = ['ordem', 'id', 'nome']

    def perform_create(self, serializer):
        serializer.save(criada_por=self.request.user)

class SetorViewSet(viewsets.ModelViewSet):
    queryset = Setor.objects.all()
    serializer_class = SetorSerializer
    search_fields = ['nome', 'descricao']
    ordering_fields = ['id', 'nome']


class AtividadeViewSet(viewsets.ModelViewSet):
    queryset = Atividade.objects.prefetch_related('setores').all()
    serializer_class = AtividadeSerializer
    filterset_fields = ['setores']
    search_fields = ['nome', 'descricao']
    ordering_fields = ['id', 'nome']


class IntegranteViewSet(viewsets.ModelViewSet):
    queryset = Integrante.objects.select_related('anjo').prefetch_related('setores', 'atividades').all()
    serializer_class = IntegranteSerializer
    filterset_fields = ['setores', 'atividades', 'anjo']
    search_fields = ['nome', 'email', 'celular']
    ordering_fields = ['id', 'nome', 'data_aniversario']


class EventoViewSet(viewsets.ModelViewSet):
    queryset = Evento.objects.select_related('atividade').prefetch_related('presentes').all()
    serializer_class = EventoSerializer
    filterset_fields = ['atividade', 'data']
    search_fields = ['atividade__nome']
    ordering_fields = ['id', 'data', 'horario']