from datetime import date
from django.contrib.auth.models import User
from rest_framework.test import APITestCase

from integra.models import Setor, Atividade, Integrante


class BaseIntegraAPITestCase(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='tester', password='senha123')
        self.client.force_authenticate(user=self.user)

        self.setor_artes, _ = Setor.objects.get_or_create(nome='Artes')
        self.setor_esporte, _ = Setor.objects.get_or_create(nome='Esporte e Lazer')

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
        self.integrante.setores.add(self.setor_artes)