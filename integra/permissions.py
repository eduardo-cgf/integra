from django.db.models import Q
from rest_framework.permissions import BasePermission, SAFE_METHODS

from .models import Integrante, MembroSetor

def _org_liberada(user, organizacao):
    if not user or not user.is_authenticated or not organizacao:
        return False
    return bool(organizacao.ativa)

def get_integrante(user, organizacao):
    if not user or not user.is_authenticated or not organizacao:
        return None
    return (
        Integrante.objects
        .filter(organizacao=organizacao, usuario=user)
        .first()
    )


def is_admin_org(user, organizacao):
    if not _org_liberada(user, organizacao):
        return False
    if user.is_superuser:
        return True
    integrante = get_integrante(user, organizacao)
    if not integrante:
        return False
    return (
        MembroSetor.objects
        .filter(integrante=integrante)
        .filter(Q(setor__is_diretoria=True) | Q(cargo__is_admin_geral=True))
        .exists()
    )


def integrante_e_admin(integrante):
    return integrante.vinculos_setor.filter(
        Q(setor__is_diretoria=True) | Q(cargo__is_admin_geral=True)
    ).exists()


def tem_acesso_org(user, organizacao):
    if not _org_liberada(user, organizacao):
        return False
    if user.is_superuser:
        return True
    return Integrante.objects.filter(organizacao=organizacao, usuario=user).exists()


def _usuario_tem_flag_cargo(user, organizacao, flag):
    if not _org_liberada(user, organizacao):
        return False
    if is_admin_org(user, organizacao):
        return True
    integrante = get_integrante(user, organizacao)
    if not integrante:
        return False
    return MembroSetor.objects.filter(integrante=integrante, **{f'cargo__{flag}': True}).exists()


def pode_gerenciar_atividades(user, organizacao):
    return _usuario_tem_flag_cargo(user, organizacao, 'pode_gerenciar_atividades')


def pode_gerenciar_abas(user, organizacao):
    return _usuario_tem_flag_cargo(user, organizacao, 'pode_gerenciar_abas')


def pode_gerenciar_usuarios(user, organizacao):
    return _usuario_tem_flag_cargo(user, organizacao, 'pode_gerenciar_usuarios')


def setores_gerencia_atividades_ids(user, organizacao):
    integrante = get_integrante(user, organizacao)
    if not integrante:
        return []
    return list(
        MembroSetor.objects
        .filter(integrante=integrante)
        .filter(Q(cargo__pode_gerenciar_atividades=True) | Q(cargo__is_admin_geral=True))
        .values_list('setor_id', flat=True)
        .distinct()
    )


def usuario_pode_acessar_aba(user, organizacao, aba, vinculos=None):
    if not user or not user.is_authenticated or not organizacao:
        return False
    if aba.organizacao_id != organizacao.id:
        return False
    if is_admin_org(user, organizacao):
        return True
    if not tem_acesso_org(user, organizacao):
        return False
    if aba.criada_por_id == user.id:
        return True
    if not aba.ativa:
        return False
    if aba.acesso_publico:
        return True
    if aba.somente_admin:
        return False

    if vinculos is None:
        integrante = get_integrante(user, organizacao)
        if not integrante:
            return False
        vinculos = list(
            MembroSetor.objects.filter(integrante=integrante).values_list('setor_id', 'cargo_id')
        )

    if not vinculos:
        return False

    cargos_req = {c.id for c in aba.cargos_permitidos.all()}
    setores_req = {s.id for s in aba.setores_permitidos.all()}

    if not cargos_req and not setores_req:
        return False
    # Regra E no mesmo vínculo (ex.: Coordenador DE Artes)
    if cargos_req and setores_req:
        return any(sid in setores_req and cid in cargos_req for sid, cid in vinculos)
    if cargos_req:
        return any(cid in cargos_req for _, cid in vinculos)
    return any(sid in setores_req for sid, _ in vinculos)


def usuario_pode_editar_aba(user, organizacao, aba):
    if not user or not user.is_authenticated or not organizacao:
        return False
    if aba.organizacao_id != organizacao.id:
        return False
    if is_admin_org(user, organizacao):
        return True
    return pode_gerenciar_abas(user, organizacao) and aba.criada_por_id == user.id


class IsSuperUser(BasePermission):
    message = 'Apenas superusuários da plataforma têm permissão para esta ação.'

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_superuser)


class IsMembroOrganizacao(BasePermission):
    message = 'Você não tem acesso a esta organização.'

    def has_permission(self, request, view):
        return tem_acesso_org(request.user, getattr(view, 'organizacao', None))


class IsAdminOrganizacao(BasePermission):
    message = 'Apenas a administração desta organização tem permissão para esta ação.'

    def has_permission(self, request, view):
        return is_admin_org(request.user, getattr(view, 'organizacao', None))


class IsGerenteUsuarios(BasePermission):
    message = 'Você não tem permissão para gerenciar usuários desta organização.'

    def has_permission(self, request, view):
        return pode_gerenciar_usuarios(request.user, getattr(view, 'organizacao', None))


class AbaPersonalizadaPermission(BasePermission):
    message = 'Sem permissão para gerenciar abas nesta organização.'

    def has_permission(self, request, view):
        org = getattr(view, 'organizacao', None)
        if not tem_acesso_org(request.user, org):
            return False
        if request.method in SAFE_METHODS:
            return True
        if request.method == 'POST':
            return pode_gerenciar_abas(request.user, org)
        return True

    def has_object_permission(self, request, view, obj):
        org = getattr(view, 'organizacao', None)
        if request.method in SAFE_METHODS:
            return usuario_pode_acessar_aba(request.user, org, obj)
        return usuario_pode_editar_aba(request.user, org, obj)


class AtividadePermission(BasePermission):
    message = 'Apenas a administração ou cargos autorizados do setor podem alterar atividades.'

    def has_permission(self, request, view):
        org = getattr(view, 'organizacao', None)
        if not tem_acesso_org(request.user, org):
            return False
        if request.method in SAFE_METHODS:
            return True
        return pode_gerenciar_atividades(request.user, org)

    def has_object_permission(self, request, view, obj):
        org = getattr(view, 'organizacao', None)
        if obj.organizacao_id != getattr(org, 'id', None):
            return False
        if request.method in SAFE_METHODS:
            return True
        if is_admin_org(request.user, org):
            return True
        setores_obj = set(obj.setores.values_list('id', flat=True))
        setores_perm = set(setores_gerencia_atividades_ids(request.user, org))
        return bool(setores_obj) and bool(setores_obj.intersection(setores_perm))