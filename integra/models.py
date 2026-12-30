from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.db.models import Q, UniqueConstraint
from django.db.models.signals import m2m_changed, post_delete
from django.dispatch import receiver
from django.utils.text import slugify

from .presets import default_modulos_ativos, default_paleta_cores, default_rotulos

HEX_VALIDATOR = RegexValidator(
    regex=r'^#[0-9A-Fa-f]{6}$',
    message='Informe uma cor hexadecimal válida (ex.: #0077b6).',
)
SLUGS_RESERVADOS = {'admin', 'api', 'app', 'static', 'media'}


def gerar_slug_unico(model_cls, nome, pk_atual=None, filtros_extra=None, max_len=70):
    base = (slugify(nome) or 'item')[:max_len]
    slug = base
    contador = 2
    filtros = filtros_extra or {}
    while (
        slug in SLUGS_RESERVADOS and not filtros
    ) or model_cls.objects.filter(slug=slug, **filtros).exclude(pk=pk_atual).exists():
        slug = f'{base}-{contador}'
        contador += 1
    return slug


class ConfigPlataforma(models.Model):
    """Singleton global (pk=1) para a landing page principal."""
    nome_plataforma = models.CharField(max_length=80, default='Integra')
    subtitulo = models.CharField(
        max_length=160,
        default='Plataforma modular de gestão para organizações',
    )
    descricao = models.TextField(
        blank=True,
        default='Selecione um subsistema abaixo para acessar.',
    )
    logo = models.ImageField(upload_to='plataforma/logos/', blank=True, null=True)
    simbolo = models.ImageField(upload_to='plataforma/simbolos/', blank=True, null=True)
    cor_primaria = models.CharField(max_length=7, default='#0077b6', validators=[HEX_VALIDATOR])
    cor_secundaria = models.CharField(max_length=7, default='#6b5ba6', validators=[HEX_VALIDATOR])
    cor_destaque = models.CharField(max_length=7, default='#f27d0c', validators=[HEX_VALIDATOR])

    class Meta:
        verbose_name = 'Configuração da Plataforma'
        verbose_name_plural = 'Configurações da Plataforma'

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        pass

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self):
        return f'Configuração da Plataforma — {self.nome_plataforma}'


class Organizacao(models.Model):
    PRESETS = [
        ('MOCIDADE', 'Mocidade / Grupo Jovem'),
        ('EM_BRANCO', 'Em branco'),
    ]

    nome = models.CharField(max_length=150)
    slug = models.SlugField(max_length=80, unique=True, blank=True)
    ativa = models.BooleanField(default=True)
    visivel_na_landing = models.BooleanField(default=True)
    preset_inicial = models.CharField(max_length=20, choices=PRESETS, default='EM_BRANCO')
    ordem_landing = models.PositiveIntegerField(default=0)
    criada_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['ordem_landing', 'nome']
        verbose_name = 'Organização'
        verbose_name_plural = 'Organizações'

    def save(self, *args, **kwargs):
        if not self.slug or self.slug in SLUGS_RESERVADOS:
            self.slug = gerar_slug_unico(Organizacao, self.nome, pk_atual=self.pk)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.nome


class ConfigOrganizacao(models.Model):
    """Configuração única (1:1) de cada organização."""
    organizacao = models.OneToOneField(
        Organizacao,
        on_delete=models.CASCADE,
        related_name='config',
    )
    nome_sistema = models.CharField(max_length=80, default='Integra')
    subtitulo = models.CharField(max_length=120, blank=True)
    tagline = models.CharField(max_length=120, blank=True)
    descricao_inicio = models.TextField(blank=True)

    logo = models.ImageField(upload_to='organizacoes/logos/', blank=True, null=True)
    simbolo = models.ImageField(upload_to='organizacoes/simbolos/', blank=True, null=True)

    cor_primaria = models.CharField(max_length=7, default='#0077b6', validators=[HEX_VALIDATOR])
    cor_secundaria = models.CharField(max_length=7, default='#6b5ba6', validators=[HEX_VALIDATOR])
    cor_destaque = models.CharField(max_length=7, default='#f27d0c', validators=[HEX_VALIDATOR])
    paleta_cores = models.JSONField(default=default_paleta_cores, blank=True)

    rotulos = models.JSONField(default=default_rotulos, blank=True)
    modulos_ativos = models.JSONField(default=default_modulos_ativos, blank=True)
    campos_extras_schema = models.JSONField(default=list, blank=True)

    class Meta:
        verbose_name = 'Configuração da Organização'
        verbose_name_plural = 'Configurações das Organizações'

    def __str__(self):
        return f'Config — {self.organizacao.nome}'


class Cargo(models.Model):
    organizacao = models.ForeignKey(
        Organizacao,
        on_delete=models.CASCADE,
        related_name='cargos',
    )
    nome = models.CharField(max_length=60)
    slug = models.SlugField(max_length=80, blank=True)
    descricao = models.TextField(blank=True)
    is_admin_geral = models.BooleanField(default=False)
    pode_gerenciar_atividades = models.BooleanField(default=False)
    pode_gerenciar_abas = models.BooleanField(default=False)
    pode_gerenciar_usuarios = models.BooleanField(default=False)
    ordem = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['ordem', 'nome']
        verbose_name = 'Cargo'
        verbose_name_plural = 'Cargos'
        constraints = [
            UniqueConstraint(fields=['organizacao', 'nome'], name='uniq_cargo_nome_por_org'),
            UniqueConstraint(fields=['organizacao', 'slug'], name='uniq_cargo_slug_por_org'),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = gerar_slug_unico(
                Cargo,
                self.nome,
                pk_atual=self.pk,
                filtros_extra={'organizacao_id': self.organizacao_id},
            )
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.nome} ({self.organizacao.slug})'


class Setor(models.Model):
    organizacao = models.ForeignKey(
        Organizacao,
        on_delete=models.CASCADE,
        related_name='setores',
    )
    nome = models.CharField(max_length=100)
    descricao = models.TextField(blank=True)
    is_diretoria = models.BooleanField(default=False)

    class Meta:
        ordering = ['nome']
        verbose_name = 'Setor'
        verbose_name_plural = 'Setores'
        constraints = [
            UniqueConstraint(fields=['organizacao', 'nome'], name='uniq_setor_nome_por_org'),
        ]

    def __str__(self):
        return f'{self.nome} ({self.organizacao.slug})'


class Atividade(models.Model):
    organizacao = models.ForeignKey(
        Organizacao,
        on_delete=models.CASCADE,
        related_name='atividades',
    )
    nome = models.CharField(max_length=100)
    descricao = models.TextField(blank=True, null=True)
    setores = models.ManyToManyField(
        Setor,
        related_name='atividades',
        blank=True,
    )
    dados_extras = models.JSONField(default=dict, blank=True)

    class Meta:
        verbose_name = 'Atividade'
        verbose_name_plural = 'Atividades'
        ordering = ['nome']

    def __str__(self):
        return self.nome


class Integrante(models.Model):
    organizacao = models.ForeignKey(
        Organizacao,
        on_delete=models.CASCADE,
        related_name='integrantes',
    )
    nome = models.CharField(max_length=150)
    data_aniversario = models.DateField(blank=True, null=True)
    celular = models.CharField(max_length=20, blank=True, null=True)
    email = models.EmailField(max_length=150, blank=True, null=True)
    usuario = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='vinculos_integrante',
    )
    anjo = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='afilhados',
        db_index=True,
    )
    setores = models.ManyToManyField(
        Setor,
        related_name='integrantes',
        blank=True,
        through='MembroSetor',
    )
    atividades = models.ManyToManyField(
        Atividade,
        related_name='integrantes',
        blank=True,
    )
    dados_extras = models.JSONField(default=dict, blank=True)

    class Meta:
        verbose_name = 'Integrante'
        verbose_name_plural = 'Integrantes'
        ordering = ['nome']
        constraints = [
            UniqueConstraint(
                fields=['organizacao', 'usuario'],
                condition=Q(usuario__isnull=False),
                name='uniq_usuario_por_org',
            ),
        ]

    def clean(self):
        if self.anjo_id and self.organizacao_id and self.anjo.organizacao_id != self.organizacao_id:
            raise ValidationError({'anjo': 'O anjo/mentor deve pertencer à mesma organização.'})

    def __str__(self):
        return self.nome


class MembroSetor(models.Model):
    integrante = models.ForeignKey(
        Integrante,
        on_delete=models.CASCADE,
        related_name='vinculos_setor',
    )
    setor = models.ForeignKey(
        Setor,
        on_delete=models.CASCADE,
        related_name='membros_vinculo',
    )
    cargo = models.ForeignKey(
        Cargo,
        on_delete=models.PROTECT,
        related_name='vinculos',
    )

    class Meta:
        verbose_name = 'Vínculo de Setor'
        verbose_name_plural = 'Vínculos de Setor'
        constraints = [
            UniqueConstraint(fields=['integrante', 'setor'], name='uniq_integrante_setor'),
        ]

    def clean(self):
        if self.integrante_id and self.setor_id and self.integrante.organizacao_id != self.setor.organizacao_id:
            raise ValidationError('Integrante e setor devem pertencer à mesma organização.')
        if self.integrante_id and self.cargo_id and self.integrante.organizacao_id != self.cargo.organizacao_id:
            raise ValidationError('Integrante e cargo devem pertencer à mesma organização.')

    def __str__(self):
        return f'{self.integrante.nome} — {self.setor.nome} ({self.cargo.nome})'


class AbaPersonalizada(models.Model):
    TIPOS_ABA = [
        ('CONTEUDO', 'Painel / Conteúdo livre'),
        ('LISTA', 'Lista / Checklist de demandas'),
        ('LINK', 'Link externo (Drive, Forms, Planilha...)'),
    ]

    organizacao = models.ForeignKey(
        Organizacao,
        on_delete=models.CASCADE,
        related_name='abas',
    )
    nome = models.CharField(max_length=60)
    slug = models.SlugField(max_length=80, blank=True)
    descricao = models.TextField(blank=True)
    cor = models.CharField(max_length=7, default='#0077b6', validators=[HEX_VALIDATOR])
    tipo = models.CharField(max_length=20, choices=TIPOS_ABA, default='CONTEUDO')
    ordem = models.PositiveIntegerField(default=0)
    ativa = models.BooleanField(default=True)

    # Controle de acesso
    acesso_publico = models.BooleanField(default=False)
    somente_admin = models.BooleanField(default=False)
    cargos_permitidos = models.ManyToManyField(
        Cargo,
        blank=True,
        related_name='abas_permitidas',
    )
    setores_permitidos = models.ManyToManyField(
        Setor,
        blank=True,
        related_name='abas_permitidas',
    )

    configuracoes = models.JSONField(default=dict, blank=True)
    criada_por = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='abas_criadas',
    )
    criada_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['ordem', 'id']
        verbose_name = 'Aba Personalizada'
        verbose_name_plural = 'Abas Personalizadas'
        constraints = [
            UniqueConstraint(fields=['organizacao', 'slug'], name='uniq_aba_slug_por_org'),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = gerar_slug_unico(
                AbaPersonalizada,
                self.nome,
                pk_atual=self.pk,
                filtros_extra={'organizacao_id': self.organizacao_id},
            )
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.nome} ({self.organizacao.slug})'


class Evento(models.Model):
    organizacao = models.ForeignKey(
        Organizacao,
        on_delete=models.CASCADE,
        related_name='eventos',
    )
    atividade = models.ForeignKey(
        Atividade,
        on_delete=models.CASCADE,
        related_name='eventos',
        db_index=True,
    )
    data = models.DateField()
    horario = models.TimeField(blank=True, null=True)
    presentes = models.ManyToManyField(
        Integrante,
        related_name='eventos_presentes',
        blank=True,
    )
    dados_extras = models.JSONField(default=dict, blank=True)

    class Meta:
        verbose_name = 'Evento'
        verbose_name_plural = 'Eventos'
        ordering = ['-data', '-horario']

    def clean(self):
        if self.atividade_id and self.organizacao_id and self.atividade.organizacao_id != self.organizacao_id:
            raise ValidationError({'atividade': 'A atividade deve pertencer à mesma organização.'})

    def __str__(self):
        hora = f' às {self.horario.strftime("%H:%M")}' if self.horario else ''
        return f'{self.atividade.nome} - {self.data.strftime("%d/%m/%Y")}{hora}'


# ---------- SIGNALS (ISOLAMENTO DE TENANT + REGRAS DE NEGÓCIO) ----------

@receiver(m2m_changed, sender=Atividade.setores.through)
def validar_org_setor_na_atividade(sender, instance, action, pk_set, **kwargs):
    if action == 'pre_add' and pk_set:
        if Setor.objects.filter(pk__in=pk_set).exclude(organizacao_id=instance.organizacao_id).exists():
            raise ValidationError('Todos os setores da atividade devem pertencer à mesma organização.')


@receiver(m2m_changed, sender=AbaPersonalizada.setores_permitidos.through)
def validar_org_setor_na_aba(sender, instance, action, pk_set, **kwargs):
    if action == 'pre_add' and pk_set:
        if Setor.objects.filter(pk__in=pk_set).exclude(organizacao_id=instance.organizacao_id).exists():
            raise ValidationError('Todos os setores da aba devem pertencer à mesma organização.')


@receiver(m2m_changed, sender=AbaPersonalizada.cargos_permitidos.through)
def validar_org_cargo_na_aba(sender, instance, action, pk_set, **kwargs):
    if action == 'pre_add' and pk_set:
        if Cargo.objects.filter(pk__in=pk_set).exclude(organizacao_id=instance.organizacao_id).exists():
            raise ValidationError('Todos os cargos da aba devem pertencer à mesma organização.')


@receiver(m2m_changed, sender=Integrante.atividades.through)
def validar_setor_na_inscricao(sender, instance, action, pk_set, **kwargs):
    if action == 'pre_add' and pk_set:
        setores_integrante = set(instance.setores.values_list('id', flat=True))
        atividades = Atividade.objects.filter(pk__in=pk_set).prefetch_related('setores')

        for atividade in atividades:
            if atividade.organizacao_id != instance.organizacao_id:
                raise ValidationError(
                    f'A atividade "{atividade.nome}" pertence a outra organização.'
                )
            setores_atividade = set(atividade.setores.values_list('id', flat=True))
            if not setores_atividade:
                continue  # atividade aberta a todos da organização
            if not setores_integrante.intersection(setores_atividade):
                raise ValidationError(
                    f'O integrante "{instance.nome}" não pertence a nenhum setor da atividade "{atividade.nome}".'
                )


@receiver(m2m_changed, sender=Evento.presentes.through)
def validar_setor_na_presenca(sender, instance, action, pk_set, **kwargs):
    if action == 'pre_add' and pk_set:
        setores_atividade = set(instance.atividade.setores.values_list('id', flat=True))
        integrantes = Integrante.objects.filter(pk__in=pk_set).prefetch_related('setores')

        for integrante in integrantes:
            if integrante.organizacao_id != instance.organizacao_id:
                raise ValidationError(
                    f'O integrante "{integrante.nome}" pertence a outra organização.'
                )
            if not setores_atividade:
                continue
            setores_integrante = set(integrante.setores.values_list('id', flat=True))
            if not setores_integrante.intersection(setores_atividade):
                raise ValidationError(
                    f'O integrante "{integrante.nome}" não pertence a nenhum setor da atividade "{instance.atividade.nome}".'
                )


@receiver(post_delete, sender=MembroSetor)
def limpar_atividades_ao_remover_vinculo(sender, instance, **kwargs):
    if not Integrante.objects.filter(pk=instance.integrante_id).exists():
        return
    integrante = instance.integrante
    setores_atuais = list(integrante.setores.values_list('id', flat=True))
    incompativeis = (
        integrante.atividades
        .filter(setores__isnull=False)
        .exclude(setores__id__in=setores_atuais)
        .distinct()
    )
    if incompativeis.exists():
        integrante.atividades.remove(*incompativeis)