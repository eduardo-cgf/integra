from datetime import date
from django.contrib.auth.models import User
from rest_framework import status

from integra.models import Integrante
from .base import BaseIntegraAPITestCase


class CrudEFiltrosAPITest(BaseIntegraAPITestCase):
    def test_crud_setor(self):
        admin_user = User.objects.create_superuser('admin_test', 'admin@meac.org', 'senha123')
        self.client.force_authenticate(user=admin_user)

        resp_post = self.client.post(
            '/api/setores/',
            {'nome': 'Comunicação', 'descricao': 'Redes sociais e divulgação', 'is_diretoria': False},
            format='json',
        )
        self.assertEqual(resp_post.status_code, status.HTTP_201_CREATED)
        setor_id = resp_post.data['id']

        resp_patch = self.client.patch(
            f'/api/setores/{setor_id}/',
            {'descricao': 'Comunicação interna e externa'},
            format='json',
        )
        self.assertEqual(resp_patch.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_patch.data['descricao'], 'Comunicação interna e externa')

        resp_del = self.client.delete(f'/api/setores/{setor_id}/')
        self.assertEqual(resp_del.status_code, status.HTTP_204_NO_CONTENT)

    def test_busca_e_filtro_integrantes(self):
        outro = Integrante.objects.create(
            nome='Carlos Souza',
            data_aniversario=date(1998, 8, 20),
            email='carlos@integra.com',
        )
        outro.setores.add(self.setor_esporte)

        resp_search = self.client.get('/api/integrantes/?search=Ana')
        self.assertEqual(resp_search.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_search.data['count'], 1)
        self.assertEqual(resp_search.data['results'][0]['nome'], 'Ana Silva')

        resp_filter = self.client.get(f'/api/integrantes/?setores={self.setor_esporte.id}')
        self.assertEqual(resp_filter.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_filter.data['count'], 1)
        self.assertEqual(resp_filter.data['results'][0]['nome'], 'Carlos Souza')

    def test_permite_multiplos_integrantes_sem_email(self):
        r1 = self.client.post(
            '/api/integrantes/',
            {'nome': 'Sem Email 1', 'data_aniversario': '2002-01-10', 'email': ''},
            format='json',
        )
        r2 = self.client.post(
            '/api/integrantes/',
            {'nome': 'Sem Email 2', 'data_aniversario': '2003-02-15', 'email': ''},
            format='json',
        )
        self.assertEqual(r1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(r2.status_code, status.HTTP_201_CREATED)