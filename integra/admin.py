from django import forms
from django.contrib import admin
from django.core.exceptions import ValidationError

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
from .presets import aplicar_preset_organizacao


@admin.register(ConfigPlataforma)
class ConfigPlataformaAdmin(admin.ModelAdmin):
    list_display = ('nome_plataforma', 'subtitulo', 'cor_primaria')

    def has_add_permission(self, request):
        return not ConfigPlataforma.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


class ConfigOrganizacaoInline(admin.StackedInline):
    model = ConfigOrganizacao
    can_delete = False
    extra = 0


@admin.register(Organizacao)
class OrganizacaoAdmin(admin.ModelAdmin):
    list_display = ('id', 'nome', 'slug', 'preset_inicial', 'ativa', 'visivel_na_landing', 'ordem_landing')
    list_filter = ('ativa', 'visivel_na_landing', 'preset_inicial')
    search_fields = ('nome', 'slug')
    inlines = [ConfigOrganizacaoInline]

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if not change:
            aplicar_preset_organizacao(obj, obj.preset_inicial, criar_setor_admin=True)


@admin.register(ConfigOrganizacao)
class ConfigOrganizacaoAdmin(admin.ModelAdmin):
    list_display = ('organizacao', 'nome_sistema', 'cor_primaria', 'cor_secundaria', 'cor_destaque')
    search_fields = ('organizacao__nome', 'nome_sistema')


@admin.register(Cargo)
class CargoAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'nome', 'organizacao', 'is_admin_geral',
        'pode_gerenciar_atividades', 'pode_gerenciar_abas', 'pode_gerenciar_usuarios', 'ordem',
    )
    list_filter = ('organizacao', 'is_admin_geral', 'pode_gerenciar_atividades', 'pode_gerenciar_abas')
    search_fields = ('nome', 'slug')


@admin.register(AbaPersonalizada)
class AbaPersonalizadaAdmin(admin.ModelAdmin):
    list_display = ('id', 'nome', 'organizacao', 'tipo', 'ordem', 'ativa', 'acesso_publico', 'somente_admin')
    list_filter = ('organizacao', 'tipo', 'ativa', 'acesso_publico', 'somente_admin')
    search_fields = ('nome', 'slug')
    filter_horizontal = ('cargos_permitidos', 'setores_permitidos')


@admin.register(Setor)
class SetorAdmin(admin.ModelAdmin):
    list_display = ('id', 'nome', 'organizacao', 'is_diretoria')
    list_filter = ('organizacao', 'is_diretoria')
    search_fields = ('nome',)


@admin.register(Atividade)
class AtividadeAdmin(admin.ModelAdmin):
    list_display = ('nome', 'organizacao')
    list_filter = ('organizacao',)
    search_fields = ('nome',)
    filter_horizontal = ('setores',)


class MembroSetorInline(admin.TabularInline):
    model = MembroSetor
    extra = 1
    fields = ('setor', 'cargo')


class IntegranteAdminForm(forms.ModelForm):
    class Meta:
        model = Integrante
        fields = '__all__'

    def clean(self):
        cleaned_data = super().clean()
        org = cleaned_data.get('organizacao')
        setores = cleaned_data.get('setores')
        atividades = cleaned_data.get('atividades')

        if atividades and org:
            setores_integrante = set(setores.values_list('id', flat=True)) if setores else set()
            invalidas = []
            for atividade in atividades:
                if atividade.organizacao_id != org.id:
                    invalidas.append(f'{atividade.nome} (outra organização)')
                    continue
                setores_atividade = set(atividade.setores.values_list('id', flat=True))
                if setores_atividade and not setores_integrante.intersection(setores_atividade):
                    invalidas.append(atividade.nome)
            if invalidas:
                raise ValidationError({'atividades': f'Atividades inválidas: {", ".join(invalidas)}.'})

        return cleaned_data


@admin.register(Integrante)
class IntegranteAdmin(admin.ModelAdmin):
    form = IntegranteAdminForm
    list_display = ('nome', 'organizacao', 'email', 'celular', 'usuario')
    search_fields = ('nome', 'email', 'celular')
    list_filter = ('organizacao', 'setores', 'atividades')
    filter_horizontal = ('atividades',)
    inlines = [MembroSetorInline]


@admin.register(Evento)
class EventoAdmin(admin.ModelAdmin):
    list_display = ('atividade', 'organizacao', 'data', 'horario')
    list_filter = ('organizacao', 'atividade', 'data')
    filter_horizontal = ('presentes',)


@admin.register(MembroSetor)
class MembroSetorAdmin(admin.ModelAdmin):
    list_display = ('id', 'integrante', 'setor', 'cargo')
    list_filter = ('setor__organizacao', 'cargo', 'setor')
    search_fields = ('integrante__nome', 'setor__nome')