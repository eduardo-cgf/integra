from datetime import date
from django.contrib.auth.models import User
from rest_framework.test import APITestCase

from integra.models import Atividade, CargoSetor, Integrante, MembroSetor, Setor


class BaseIntegraAPITestCase(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='tester', password='senha123')
        self.client.force_authenticate(user=self.user)

        self.setor_artes, _ = Setor.objects.get_or_create(nome='Artes')
        self.setor_esporte, _ = Setor.objects.get_or_create(nome='Esporte e Lazer')
        self.setor_diretoria, _ = Setor.objects.get_or_create(
            nome='Diretoria',
            defaults={'is_diretoria': True},
        )
        if not self.setor_diretoria.is_diretoria:
            self.setor_diretoria.is_diretoria = True
            self.setor_diretoria.save(update_fields=['is_diretoria'])

        self.ativ_artes = Atividade.objects.create(nome='Ensaio de Teatro')
        self.ativ_artes.setores.add(self.setor_artes)

        self.ativ_esporte = Atividade.objects.create(nome='Gincana da Mocidade')
        self.ativ_esporte.setores.add(self.setor_esporte)

        self.ativ_mista = Atividade.objects.create(nome='Encontro Cultural e Esportivo')
        self.ativ_mista.setores.add(self.setor_artes, self.setor_esporte)

        self.integrante = Integrante.objects.create(
            nome='Ana Silva',
            data_aniversario=date(2000, 5, 15),
            email='ana@integra.com',
            celular='62999990000',
        )
        MembroSetor.objects.create(
            integrante=self.integrante,
            setor=self.setor_artes,
            cargo=CargoSetor.TRABALHADOR,
        )

    def criar_usuario_com_vinculos(
        self,
        username,
        nome,
        vinculos,
        email=None,
        password='senha123',
        data_aniversario=date(2001, 1, 1),
    ):
        """Cria User + Integrante (1:1) com uma lista de tuplas (setor, cargo)."""
        user = User.objects.create_user(
            username=username,
            email=email or f'{username}@integra.com',
            password=password,
        )
        integrante = Integrante.objects.create(
            nome=nome,
            data_aniversario=data_aniversario,
            email=email,
            usuario=user,
        )
        for setor, cargo in vinculos:
            MembroSetor.objects.create(
                integrante=integrante,
                setor=setor,
                cargo=cargo,
            )
        return user, integrante