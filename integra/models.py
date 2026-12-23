from django.db import models
from django.core.exceptions import ValidationError
from django.db.models.signals import m2m_changed
from django.dispatch import receiver
from django.utils.text import slugify
from django.contrib.auth.models import User
from django.db.models.signals import post_delete


class CargoSetor(models.TextChoices):
    TRABALHADOR = 'TRABALHADOR', 'Trabalhador'
    COORDENADOR = 'COORDENADOR', 'Coordenador'


class AbaPersonalizada(models.Model):
    CORES_MEAC = [
        ('#0077b6', 'Azul MEAC'),
        ('#76b82a', 'Verde MEAC'),
        ('#ffc200', 'Amarelo MEAC'),
        ('#6b5ba6', 'Roxo MEAC'),
        ('#d61a1a', 'Vermelho MEAC'),
        ('#f27d0c', 'Laranja MEAC'),
    ]

    TIPOS_ABA = [
        ('CONTEUDO', 'Painel / Conteúdo livre'),
        ('LISTA', 'Lista / Checklist de demandas'),
        ('LINK', 'Link externo (Drive, Forms, Planilha...)'),
    ]

    nome = models.CharField(max_length=60)
    slug = models.SlugField(max_length=80, unique=True, blank=True)
    descricao = models.TextField(blank=True)
    cor = models.CharField(max_length=7, choices=CORES_MEAC, default='#0077b6')
    tipo = models.CharField(max_length=20, choices=TIPOS_ABA, default='CONTEUDO')
    ordem = models.PositiveIntegerField(default=0)
    ativa = models.BooleanField(default=True)

    # Controle de acesso ("Quem pode acessar essa aba?")
    acesso_publico = models.BooleanField(default=False)
    somente_cargos_permitidos = models.BooleanField(default=False)
    cargos_permitidos = models.JSONField(default=list, blank=True)  # ex.: ['COORDENADOR', 'TRABALHADOR']
    setores_permitidos = models.ManyToManyField(
        'Setor',
        blank=True,
        related_name='abas_permitidas',
    )

    # Espaço extensível para as configurações futuras que o chefe pedir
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

    def save(self, *args, **kwargs):
        if not self.slug:
            base = (slugify(self.nome) or 'aba')[:70]
            slug = base
            contador = 2
            while AbaPersonalizada.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base}-{contador}'
                contador += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return self.nome


class Setor(models.Model):
    nome = models.CharField(max_length=100, unique=True)
    descricao = models.TextField(blank=True)
    is_diretoria = models.BooleanField(default=False)

    def __str__(self):
        return self.nome


class Atividade(models.Model):
    nome = models.CharField(max_length=100)
    descricao = models.TextField(blank=True, null=True)
    setores = models.ManyToManyField(
        Setor,
        related_name='atividades',
        blank=True,
    )

    class Meta:
        verbose_name = 'Atividade'
        verbose_name_plural = 'Atividades'
        ordering = ['nome']

    def __str__(self):
        return self.nome


class Integrante(models.Model):
    nome = models.CharField(max_length=150)
    data_aniversario = models.DateField()
    celular = models.CharField(max_length=20, blank=True, null=True)
    email = models.EmailField(max_length=150, blank=True, null=True)
    usuario = models.OneToOneField(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='integrante',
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

    class Meta:
        verbose_name = 'Integrante'
        verbose_name_plural = 'Integrantes'
        ordering = ['nome']

    def __str__(self):
        return self.nome


class MembroSetor(models.Model):
    integrante = models.ForeignKey(
        'Integrante',
        on_delete=models.CASCADE,
        related_name='vinculos_setor',
    )
    setor = models.ForeignKey(
        'Setor',
        on_delete=models.CASCADE,
        related_name='membros_vinculo',
    )
    cargo = models.CharField(
        max_length=20,
        choices=CargoSetor.choices,
        default=CargoSetor.TRABALHADOR,
    )

    class Meta:
        unique_together = ('integrante', 'setor')
        verbose_name = 'Vínculo de Setor'
        verbose_name_plural = 'Vínculos de Setor'

    def __str__(self):
        return f'{self.integrante.nome} — {self.setor.nome} ({self.get_cargo_display()})'


class Evento(models.Model):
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

    class Meta:
        verbose_name = 'Evento'
        verbose_name_plural = 'Eventos'
        ordering = ['-data', '-horario']

    def __str__(self):
        hora = f' às {self.horario.strftime("%H:%M")}' if self.horario else ''
        return f'{self.atividade.nome} - {self.data.strftime("%d/%m/%Y")}{hora}'


@receiver(m2m_changed, sender=Integrante.atividades.through)
def validar_setor_na_inscricao(sender, instance, action, pk_set, **kwargs):
    if action == 'pre_add' and pk_set:
        setores_integrante = set(instance.setores.values_list('id', flat=True))
        atividades = Atividade.objects.filter(pk__in=pk_set).prefetch_related('setores')

        for atividade in atividades:
            setores_atividade = set(atividade.setores.values_list('id', flat=True))
            if not setores_integrante.intersection(setores_atividade):
                raise ValidationError(
                    f'O integrante "{instance.nome}" não pertence a nenhum setor da atividade "{atividade.nome}".'
                )

@receiver(m2m_changed, sender=Evento.presentes.through)
def validar_setor_na_presenca(sender, instance, action, pk_set, **kwargs):
    if action == 'pre_add' and pk_set:
        setores_atividade = set(instance.atividade.setores.values_list('id', flat=True))
        if (setores_atividade is None) or (not setores_atividade):
            return  
        
        integrantes = Integrante.objects.filter(pk__in=pk_set).prefetch_related('setores')

        for integrante in integrantes:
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