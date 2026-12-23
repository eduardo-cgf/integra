from django.contrib.auth.models import User
from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import AbaPersonalizada, Atividade, Evento, Integrante, MembroSetor, Setor
from .permissions import (
    AbaPersonalizadaPermission,
    AtividadePermission,
    IsDiretoria,
    get_integrante,
    is_coordenador,
    is_diretoria,
    setores_coordenados_ids,
    usuario_pode_acessar_aba,
)
from .serializers import (
    AbaPersonalizadaSerializer,
    AtividadeSerializer,
    EventoSerializer,
    IntegranteSerializer,
    SetorSerializer,
    UsuarioSerializer,
)


class MeAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        integrante = get_integrante(user)
        vinculos = []
        if integrante:
            for v in MembroSetor.objects.filter(integrante=integrante).select_related('setor'):
                vinculos.append({
                    'setor': v.setor_id,
                    'setor_nome': v.setor.nome,
                    'cargo': v.cargo,
                    'cargo_display': v.get_cargo_display(),
                    'is_diretoria': v.setor.is_diretoria,
                })

        diretoria = is_diretoria(user)
        coordenador = is_coordenador(user)

        return Response({
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'is_superuser': user.is_superuser,
            'integrante_id': integrante.id if integrante else None,
            'integrante_nome': integrante.nome if integrante else None,
            'is_diretoria': diretoria,
            'is_coordenador': coordenador,
            'pode_gerenciar_abas': diretoria or coordenador,
            'vinculos': vinculos,
        })


class UsuarioViewSet(viewsets.ModelViewSet):
    queryset = User.objects.select_related('integrante').all().order_by('username')
    serializer_class = UsuarioSerializer
    permission_classes = [IsDiretoria]
    search_fields = ['username', 'email']

    def perform_destroy(self, instance):
        if instance.id == self.request.user.id:
            raise ValidationError('Você não pode excluir o próprio usuário logado.')
        super().perform_destroy(instance)


class AbaPersonalizadaViewSet(viewsets.ModelViewSet):
    serializer_class = AbaPersonalizadaSerializer
    permission_classes = [AbaPersonalizadaPermission]
    search_fields = ['nome', 'descricao']
    ordering_fields = ['ordem', 'id', 'nome']

    def get_queryset(self):
        user = self.request.user
        qs = AbaPersonalizada.objects.prefetch_related('setores_permitidos').all()
        if is_diretoria(user):
            return qs

        integrante = get_integrante(user)
        vinculos = (
            list(MembroSetor.objects.filter(integrante=integrante).values_list('setor_id', 'cargo'))
            if integrante else []
        )
        ids_permitidos = [aba.id for aba in qs if usuario_pode_acessar_aba(user, aba, vinculos=vinculos)]
        return qs.filter(id__in=ids_permitidos)

    def perform_create(self, serializer):
        serializer.save(criada_por=self.request.user)


class SetorViewSet(viewsets.ModelViewSet):
    queryset = Setor.objects.all().order_by('nome')
    serializer_class = SetorSerializer
    search_fields = ['nome', 'descricao']
    ordering_fields = ['id', 'nome']

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [IsAuthenticated()]
        return [IsDiretoria()]


class AtividadeViewSet(viewsets.ModelViewSet):
    queryset = Atividade.objects.prefetch_related('setores').all()
    serializer_class = AtividadeSerializer
    permission_classes = [AtividadePermission]

    def _validar_setores_coordenador(self, setores):
        user = self.request.user
        if is_diretoria(user):
            return
        if not setores:
            raise PermissionDenied('Apenas a Diretoria pode criar ou deixar atividades abertas a todos os setores.')
        setores_coord = set(setores_coordenados_ids(user))
        nao_permitidos = [s.nome for s in setores if s.id not in setores_coord]
        if nao_permitidos:
            raise PermissionDenied(
                f'Você só pode vincular atividades aos setores que coordena: {", ".join(nao_permitidos)}.'
            )

    def perform_create(self, serializer):
        self._validar_setores_coordenador(serializer.validated_data.get('setores', []))
        serializer.save()

    def perform_update(self, serializer):
        if 'setores' in serializer.validated_data:
            self._validar_setores_coordenador(serializer.validated_data['setores'])
        serializer.save()


class IntegranteViewSet(viewsets.ModelViewSet):
    queryset = (
        Integrante.objects
        .select_related('anjo', 'usuario')
        .prefetch_related('setores', 'atividades', 'vinculos_setor__setor')
        .all()
    )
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