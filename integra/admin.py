from django import forms
from django.contrib import admin
from django.core.exceptions import ValidationError
from .models import Setor, Atividade, Integrante, Evento, AbaPersonalizada, MembroSetor


class MembroSetorInline(admin.TabularInline):
    model = MembroSetor
    extra = 1
    fields = ('setor', 'cargo')

@admin.register(AbaPersonalizada)
class AbaPersonalizadaAdmin(admin.ModelAdmin):
    list_display = ('id', 'nome', 'tipo', 'ordem', 'ativa', 'acesso_publico', 'somente_cargos_permitidos')
    list_filter = ('tipo', 'ativa', 'acesso_publico', 'somente_cargos_permitidos')
    search_fields = ('nome', 'slug')


@admin.register(Setor)
class SetorAdmin(admin.ModelAdmin):
    list_display = ('id', 'nome', 'is_diretoria', 'descricao')
    list_filter = ('is_diretoria',)
    search_fields = ('nome',)


@admin.register(Atividade)
class AtividadeAdmin(admin.ModelAdmin):
    list_display = ('nome',)
    search_fields = ('nome',)
    filter_horizontal = ('setores',)


class IntegranteAdminForm(forms.ModelForm):
    class Meta:
        model = Integrante
        fields = '__all__'

    def clean(self):
        cleaned_data = super().clean()
        setores = cleaned_data.get('setores')
        atividades = cleaned_data.get('atividades')

        if atividades:
            setores_integrante = set(setores.values_list('id', flat=True)) if setores else set()
            atividades_invalidas = []

            for atividade in atividades:
                setores_atividade = set(atividade.setores.values_list('id', flat=True))
                if not setores_integrante.intersection(setores_atividade):
                    atividades_invalidas.append(atividade.nome)

            if atividades_invalidas:
                raise ValidationError({
                    'atividades': (
                        f'O integrante não pertence a nenhum setor permitido para: '
                        f'{", ".join(atividades_invalidas)}.'
                    )
                })

        return cleaned_data


@admin.register(Integrante)
class IntegranteAdmin(admin.ModelAdmin):
    form = IntegranteAdminForm
    list_display = ('nome', 'email', 'celular', 'anjo')
    search_fields = ('nome', 'email', 'celular')
    list_filter = ('setores', 'atividades')
    filter_horizontal = ('atividades',)
    inlines = [MembroSetorInline]


@admin.register(Evento)
class EventoAdmin(admin.ModelAdmin):
    list_display = ('atividade', 'data', 'horario')
    list_filter = ('atividade', 'data')
    filter_horizontal = ('presentes',)


@admin.register(MembroSetor)
class MembroSetorAdmin(admin.ModelAdmin):
    list_display = ('id', 'integrante', 'setor', 'cargo')
    list_filter = ('cargo', 'setor')
    search_fields = ('integrante__nome', 'setor__nome')