from django.db import models
from django.core.exceptions import ValidationError
from django.db.models.signals import m2m_changed
from django.dispatch import receiver

class Setor(models.Model):
    nome = models.CharField(max_length=100)
    descricao = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name = 'Setor'
        verbose_name_plural = 'Setores'
        ordering = ['nome']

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
    email = models.EmailField(max_length=150, unique=True, blank=True, null=True)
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

@receiver(m2m_changed, sender=Integrante.setores.through)
def remover_atividades_ao_sair_do_setor(sender, instance, action, pk_set, **kwargs):
    if action in ('post_remove', 'post_clear'):
        setores_atuais = set(instance.setores.values_list('id', flat=True))
        atividades_para_remover = []

        for atividade in instance.atividades.prefetch_related('setores'):
            setores_atividade = set(atividade.setores.values_list('id', flat=True))
            if not setores_atuais.intersection(setores_atividade):
                atividades_para_remover.append(atividade)

        if atividades_para_remover:
            instance.atividades.remove(*atividades_para_remover)