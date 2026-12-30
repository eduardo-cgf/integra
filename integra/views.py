from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404
from django.views.generic import TemplateView
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    AbaPersonalizada,
    Atividade,
    Cargo,
    ConfigOrganizacao,
    ConfigPlataforma,
    Evento,
    Integrante,
    MembroSetor,
    Organizacao,
    Setor,
)
from .permissions import (
    AbaPersonalizadaPermission,
    AtividadePermission,
    IsAdminOrganizacao,
    IsGerenteUsuarios,
    IsMembroOrganizacao,
    IsSuperUser,
    get_integrante,
    is_admin_org,
    pode_gerenciar_abas,
    pode_gerenciar_atividades,
    pode_gerenciar_usuarios,
    setores_gerencia_atividades_ids,
    tem_acesso_org,
    usuario_pode_acessar_aba,
    integrante_e_admin,
)
from .presets import aplicar_preset_organizacao
from .serializers import (
    AbaPersonalizadaSerializer,
    AtividadeSerializer,
    CargoSerializer,
    ConfigOrganizacaoSerializer,
    ConfigPlataformaSerializer,
    EventoSerializer,
    IntegranteSerializer,
    OrganizacaoAdminSerializer,
    OrganizacaoPublicaSerializer,
    SetorSerializer,
    UsuarioOrgSerializer,
)


# ---------- PÁGINAS HTML ----------

class AppOrganizacaoView(TemplateView):
    template_name = 'integra/index.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        org = get_object_or_404(Organizacao.objects.select_related('config'), slug=kwargs['org_slug'], ativa=True)
        context['organizacao'] = org
        context['org_slug'] = org.slug
        return context


# ---------- MIXIN MULTI-TENANT ----------

class OrganizacaoViewMixin:
    def initial(self, request, *args, **kwargs):
        slug = self.kwargs.get('org_slug')
        org = (
            Organizacao.objects
            .select_related('config')
            .filter(slug=slug, ativa=True)
            .first()
        )
        if not org:
            raise NotFound('Organização não encontrada.')
        self.organizacao = org
        super().initial(request, *args, **kwargs)

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['organizacao'] = getattr(self, 'organizacao', None)
        return ctx


# ---------- PLATAFORMA (LANDING PAGE) ----------

class ConfigPlataformaAPIView(APIView):
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_authenticators(self):
        if self.request and self.request.method == 'GET':
            return []
        return super().get_authenticators()

    def get_permissions(self):
        if self.request.method == 'GET':
            return [AllowAny()]
        return [IsSuperUser()]

    def get(self, request):
        cfg = ConfigPlataforma.load()
        return Response(ConfigPlataformaSerializer(cfg, context={'request': request}).data)

    def patch(self, request):
        cfg = ConfigPlataforma.load()
        serializer = ConfigPlataformaSerializer(cfg, data=request.data, partial=True, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class OrganizacaoViewSet(viewsets.ModelViewSet):
    lookup_field = 'slug'
    search_fields = ['nome', 'slug']
    ordering_fields = ['ordem_landing', 'nome', 'id']

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        return [IsSuperUser()]

    def get_serializer_class(self):
        if self.request.user and self.request.user.is_superuser:
            return OrganizacaoAdminSerializer
        return OrganizacaoPublicaSerializer

    def get_queryset(self):
        qs = Organizacao.objects.select_related('config').all()
        if self.request.user and self.request.user.is_superuser:
            return qs
        return qs.filter(ativa=True, visivel_na_landing=True)

    def perform_create(self, serializer):
        org = serializer.save()
        aplicar_preset_organizacao(org, org.preset_inicial, criar_setor_admin=True)


# ---------- CONFIG & IDENTIDADE DA ORGANIZAÇÃO ----------

class ConfigOrganizacaoPublicaAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, org_slug):
        org = get_object_or_404(Organizacao.objects.select_related('config'), slug=org_slug, ativa=True)
        cfg, _ = ConfigOrganizacao.objects.get_or_create(organizacao=org)
        return Response(ConfigOrganizacaoSerializer(cfg, context={'request': request}).data)


class ConfigOrganizacaoAPIView(OrganizacaoViewMixin, APIView):
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_permissions(self):
        if self.request.method == 'GET':
            return [IsMembroOrganizacao()]
        return [IsAdminOrganizacao()]

    def get(self, request, org_slug):
        cfg, _ = ConfigOrganizacao.objects.get_or_create(organizacao=self.organizacao)
        return Response(ConfigOrganizacaoSerializer(cfg, context={'request': request}).data)

    def patch(self, request, org_slug):
        cfg, _ = ConfigOrganizacao.objects.get_or_create(organizacao=self.organizacao)
        serializer = ConfigOrganizacaoSerializer(
            cfg,
            data=request.data,
            partial=True,
            context={'request': request, 'organizacao': self.organizacao},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class MeAPIView(OrganizacaoViewMixin, APIView):
    permission_classes = [IsMembroOrganizacao]

    def get(self, request, org_slug):
        user = request.user
        org = self.organizacao
        integrante = get_integrante(user, org)
        vinculos = []
        if integrante:
            for v in MembroSetor.objects.filter(integrante=integrante).select_related('setor', 'cargo'):
                vinculos.append({
                    'setor': v.setor_id,
                    'setor_nome': v.setor.nome,
                    'cargo': v.cargo_id,
                    'cargo_nome': v.cargo.nome,
                    'is_diretoria': v.setor.is_diretoria,
                    'is_admin_geral': v.cargo.is_admin_geral,
                    'pode_gerenciar_atividades': v.cargo.pode_gerenciar_atividades,
                    'pode_gerenciar_abas': v.cargo.pode_gerenciar_abas,
                    'pode_gerenciar_usuarios': v.cargo.pode_gerenciar_usuarios,
                })

        admin = is_admin_org(user, org)
        return Response({
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'is_superuser': user.is_superuser,
            'organizacao': {
                'id': org.id,
                'nome': org.nome,
                'slug': org.slug,
                'ativa': org.ativa,
                'visivel_na_landing': org.visivel_na_landing,
            },
            'integrante_id': integrante.id if integrante else None,
            'integrante_nome': integrante.nome if integrante else None,
            'tem_acesso_org': tem_acesso_org(user, org),
            'is_admin': admin,
            'pode_gerenciar_atividades': pode_gerenciar_atividades(user, org),
            'pode_gerenciar_abas': pode_gerenciar_abas(user, org),
            'pode_gerenciar_usuarios': pode_gerenciar_usuarios(user, org),
            'setores_gerencia_atividades': setores_gerencia_atividades_ids(user, org),
            'vinculos': vinculos,
        })


# ---------- ENTIDADES DO TENANT ----------

class CargoViewSet(OrganizacaoViewMixin, viewsets.ModelViewSet):
    serializer_class = CargoSerializer
    search_fields = ['nome', 'descricao']
    ordering_fields = ['ordem', 'nome', 'id']

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [IsMembroOrganizacao()]
        return [IsAdminOrganizacao()]

    def get_queryset(self):
        return Cargo.objects.filter(organizacao=self.organizacao)

    def perform_create(self, serializer):
        serializer.save(organizacao=self.organizacao)

    def perform_destroy(self, instance):
        if instance.vinculos.exists():
            raise ValidationError('Não é possível excluir um cargo que possui pessoas vinculadas.')
        super().perform_destroy(instance)


class SetorViewSet(OrganizacaoViewMixin, viewsets.ModelViewSet):
    serializer_class = SetorSerializer
    search_fields = ['nome', 'descricao']
    ordering_fields = ['id', 'nome']

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [IsMembroOrganizacao()]
        return [IsAdminOrganizacao()]

    def get_queryset(self):
        return Setor.objects.filter(organizacao=self.organizacao).order_by('nome')

    def perform_create(self, serializer):
        serializer.save(organizacao=self.organizacao)


class AtividadeViewSet(OrganizacaoViewMixin, viewsets.ModelViewSet):
    serializer_class = AtividadeSerializer
    permission_classes = [AtividadePermission]
    search_fields = ['nome', 'descricao']
    ordering_fields = ['id', 'nome']

    def get_queryset(self):
        return Atividade.objects.filter(organizacao=self.organizacao).prefetch_related('setores')

    def _validar_setores(self, setores):
        user = self.request.user
        if is_admin_org(user, self.organizacao):
            return
        if not setores:
            raise PermissionDenied('Apenas a administração pode criar atividades abertas a todos os setores.')
        permitidos = set(setores_gerencia_atividades_ids(user, self.organizacao))
        nao_permitidos = [s.nome for s in setores if s.id not in permitidos]
        if nao_permitidos:
            raise PermissionDenied(
                f'Você não tem permissão para vincular atividades aos setores: {", ".join(nao_permitidos)}.'
            )

    def perform_create(self, serializer):
        self._validar_setores(serializer.validated_data.get('setores', []))
        serializer.save(organizacao=self.organizacao)

    def perform_update(self, serializer):
        if 'setores' in serializer.validated_data:
            self._validar_setores(serializer.validated_data['setores'])
        serializer.save()


class IntegranteViewSet(OrganizacaoViewMixin, viewsets.ModelViewSet):
    serializer_class = IntegranteSerializer
    permission_classes = [IsMembroOrganizacao]
    filterset_fields = ['setores', 'atividades', 'anjo']
    search_fields = ['nome', 'email', 'celular']
    ordering_fields = ['id', 'nome', 'data_aniversario']

    def get_permissions(self):
        if self.action == 'destroy':
            return [IsAdminOrganizacao()]
        return super().get_permissions()

    def get_queryset(self):
        return (
            Integrante.objects
            .filter(organizacao=self.organizacao)
            .select_related('anjo', 'usuario')
            .prefetch_related('setores', 'atividades', 'vinculos_setor__setor', 'vinculos_setor__cargo')
        )

    def perform_create(self, serializer):
        serializer.save(organizacao=self.organizacao)


class EventoViewSet(OrganizacaoViewMixin, viewsets.ModelViewSet):
    serializer_class = EventoSerializer
    permission_classes = [IsMembroOrganizacao]
    filterset_fields = ['atividade', 'data']
    search_fields = ['atividade__nome']
    ordering_fields = ['id', 'data', 'horario']

    def get_queryset(self):
        return (
            Evento.objects
            .filter(organizacao=self.organizacao)
            .select_related('atividade')
            .prefetch_related('presentes')
        )

    def perform_create(self, serializer):
        serializer.save(organizacao=self.organizacao)


class AbaPersonalizadaViewSet(OrganizacaoViewMixin, viewsets.ModelViewSet):
    serializer_class = AbaPersonalizadaSerializer
    permission_classes = [AbaPersonalizadaPermission]
    search_fields = ['nome', 'descricao']
    ordering_fields = ['ordem', 'id', 'nome']

    def get_queryset(self):
        user = self.request.user
        org = self.organizacao
        qs = (
            AbaPersonalizada.objects
            .filter(organizacao=org)
            .prefetch_related('setores_permitidos', 'cargos_permitidos')
        )
        if is_admin_org(user, org):
            return qs

        integrante = get_integrante(user, org)
        vinculos = (
            list(MembroSetor.objects.filter(integrante=integrante).values_list('setor_id', 'cargo_id'))
            if integrante else []
        )
        ids_permitidos = [aba.id for aba in qs if usuario_pode_acessar_aba(user, org, aba, vinculos=vinculos)]
        return qs.filter(id__in=ids_permitidos)

    def perform_create(self, serializer):
        serializer.save(organizacao=self.organizacao, criada_por=self.request.user)


class UsuarioViewSet(OrganizacaoViewMixin, viewsets.ModelViewSet):
    serializer_class = UsuarioOrgSerializer
    permission_classes = [IsGerenteUsuarios]
    search_fields = ['username', 'email']

    def get_queryset(self):
        return (
            User.objects
            .filter(vinculos_integrante__organizacao=self.organizacao)
            .distinct()
            .order_by('username')
        )

    def perform_destroy(self, instance):
        if instance.id == self.request.user.id:
            raise ValidationError('Você não pode remover o próprio usuário logado.')
        if instance.is_superuser and not self.request.user.is_superuser:
            raise PermissionDenied('Apenas superusuários podem desvincular um superusuário.')

        if is_admin_org(instance, self.organizacao) and not is_admin_org(self.request.user, self.organizacao):
            raise PermissionDenied('Apenas a administração pode remover a conta de um administrador.')

        Integrante.objects.filter(organizacao=self.organizacao, usuario=instance).update(usuario=None)
        em_outra_org = Integrante.objects.filter(usuario=instance).exists()
        if not instance.is_superuser and not em_outra_org:
            instance.delete()

    @action(detail=False, methods=['post'], permission_classes=[IsSuperUser])
    def vincular_existente(self, request, org_slug=None):
        username = (request.data.get('username') or '').strip()
        integrante_id = request.data.get('integrante_id')
        user = User.objects.filter(username=username).first()
        if not user:
            return Response({'detail': 'Usuário não encontrado.'}, status=status.HTTP_404_NOT_FOUND)
        integrante = Integrante.objects.filter(organizacao=self.organizacao, id=integrante_id).first()
        if not integrante:
            return Response({'detail': 'Integrante não encontrado nesta organização.'}, status=status.HTTP_404_NOT_FOUND)
        if integrante.usuario_id and integrante.usuario_id != user.id:
            return Response({'detail': 'Este integrante já está vinculado a outro usuário.'}, status=status.HTTP_400_BAD_REQUEST)
        Integrante.objects.filter(organizacao=self.organizacao, usuario=user).update(usuario=None)
        integrante.usuario = user
        integrante.save(update_fields=['usuario'])
        return Response(self.get_serializer(user).data)