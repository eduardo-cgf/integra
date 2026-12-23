from django.core.exceptions import ObjectDoesNotExist
from rest_framework.permissions import BasePermission, SAFE_METHODS

from .models import CargoSetor, MembroSetor


def get_integrante(user):
    if not user or not user.is_authenticated:
        return None
    try:
        return user.integrante
    except ObjectDoesNotExist:
        return None


def is_diretoria(user):
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    integrante = get_integrante(user)
    if not integrante:
        return False
    return MembroSetor.objects.filter(integrante=integrante, setor__is_diretoria=True).exists()


def setores_coordenados_ids(user):
    integrante = get_integrante(user)
    if not integrante:
        return []
    return list(
        MembroSetor.objects
        .filter(integrante=integrante, cargo=CargoSetor.COORDENADOR)
        .values_list('setor_id', flat=True)
    )


def is_coordenador(user, setor_ids=None):
    if not user or not user.is_authenticated:
        return False
    integrante = get_integrante(user)
    if not integrante:
        return False
    qs = MembroSetor.objects.filter(integrante=integrante, cargo=CargoSetor.COORDENADOR)
    if setor_ids is not None:
        qs = qs.filter(setor_id__in=setor_ids)
    return qs.exists()


def usuario_pode_acessar_aba(user, aba, vinculos=None):
    if not user or not user.is_authenticated:
        return False
    if is_diretoria(user):
        return True
    if aba.criada_por_id == user.id:
        return True
    if not aba.ativa:
        return False
    if aba.acesso_publico:
        return True
    if aba.somente_cargos_permitidos:
        return False

    if vinculos is None:
        integrante = get_integrante(user)
        if not integrante:
            return False
        vinculos = list(
            MembroSetor.objects.filter(integrante=integrante).values_list('setor_id', 'cargo')
        )

    if not vinculos:
        return False

    cargos_req = set(aba.cargos_permitidos or [])
    setores_req = {s.id for s in aba.setores_permitidos.all()}

    if not cargos_req and not setores_req:
        return False
    # Ambos definidos -> regra E no mesmo vínculo (ex.: Coordenador DE Artes)
    if cargos_req and setores_req:
        return any(sid in setores_req and cargo in cargos_req for sid, cargo in vinculos)
    # Apenas cargo(s) -> qualquer setor com aquele cargo
    if cargos_req:
        return any(cargo in cargos_req for _, cargo in vinculos)
    # Apenas setor(es) -> qualquer cargo naquele setor
    return any(sid in setores_req for sid, _ in vinculos)


def usuario_pode_editar_aba(user, aba):
    if not user or not user.is_authenticated:
        return False
    if is_diretoria(user):
        return True
    return is_coordenador(user) and aba.criada_por_id == user.id


class IsDiretoria(BasePermission):
    message = 'Apenas integrantes da Diretoria têm permissão para esta ação.'

    def has_permission(self, request, view):
        return is_diretoria(request.user)


class AbaPersonalizadaPermission(BasePermission):
    message = 'Apenas Diretoria ou Coordenadores podem gerenciar abas.'

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        if request.method == 'POST':
            return is_diretoria(request.user) or is_coordenador(request.user)
        return True

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return usuario_pode_acessar_aba(request.user, obj)
        return usuario_pode_editar_aba(request.user, obj)


class AtividadePermission(BasePermission):
    message = 'Apenas Diretoria ou Coordenadores do setor podem alterar atividades.'

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        return is_diretoria(request.user) or is_coordenador(request.user)

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        if is_diretoria(request.user):
            return True
        setor_ids = list(obj.setores.values_list('id', flat=True))
        return bool(setor_ids) and is_coordenador(request.user, setor_ids=setor_ids)