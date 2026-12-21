from datetime import date
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Setor, NomeSetor, Atividade, Integrante, Evento


class AutenticacaoAPITest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='admin_test', password='senha123')

    def test_acesso_negado_sem_token(self):
        response = self.client.get('/api/setores/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_obter_token_e_acessar_endpoint(self):
        token_resp = self.client.post(
            reverse('token_obtain_pair'),
            {'username': 'admin_test', 'password': 'senha123'},
            format='json',
        )
        self.assertEqual(token_resp.status_code, status.HTTP_200_OK)
        access_token = token_resp.data['access']

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        response = self.client.get('/api/setores/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class IntegraRegrasECrudTest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='tester', password='senha123')
        self.client.force_authenticate(user=self.user)

        self.setor_artes, _ = Setor.objects.get_or_create(nome=NomeSetor.ARTES)
        self.setor_esporte, _ = Setor.objects.get_or_create(nome=NomeSetor.ESPORTE_E_LAZER)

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

    # --- Setor como Enum (somente leitura na API e populado por migration) ---

    def test_todos_setores_oficiais_populados(self):
        codigos_banco = set(Setor.objects.values_list('nome', flat=True))
        self.assertEqual(codigos_banco, set(NomeSetor.values))

    def test_setor_somente_leitura_na_api(self):
        resp_list = self.client.get('/api/setores/')
        self.assertEqual(resp_list.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_list.data['count'], len(NomeSetor.values))

        resp_detail = self.client.get(f'/api/setores/{self.setor_artes.id}/')
        self.assertEqual(resp_detail.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_detail.data['nome_display'], 'Artes')

        resp_post = self.client.post('/api/setores/', {'nome': NomeSetor.PROMOCOES}, format='json')
        self.assertEqual(resp_post.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

        resp_put = self.client.put(
            f'/api/setores/{self.setor_artes.id}/',
            {'nome': NomeSetor.ARTES, 'descricao': 'Alterado'},
            format='json',
        )
        self.assertEqual(resp_put.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

        resp_patch = self.client.patch(
            f'/api/setores/{self.setor_artes.id}/',
            {'descricao': 'Alterado'},
            format='json',
        )
        self.assertEqual(resp_patch.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

        resp_del = self.client.delete(f'/api/setores/{self.setor_artes.id}/')
        self.assertEqual(resp_del.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_bloqueia_setor_fora_do_enum_via_orm(self):
        with self.assertRaises(ValidationError):
            Setor.objects.create(nome='SETOR_INEXISTENTE')

    # --- Regras de Negócio (Setor x Atividade) ---

    def test_permite_inscricao_em_atividade_do_proprio_setor(self):
        resp = self.client.patch(
            f'/api/integrantes/{self.integrante.id}/',
            {'atividades': [self.ativ_artes.id]},
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn(self.ativ_artes, self.integrante.atividades.all())

    def test_bloqueia_inscricao_em_atividade_de_outro_setor_via_api(self):
        resp = self.client.patch(
            f'/api/integrantes/{self.integrante.id}/',
            {'atividades': [self.ativ_esporte.id]},
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('atividades', resp.data)

    def test_bloqueia_inscricao_em_atividade_de_outro_setor_via_orm(self):
        with self.assertRaises(ValidationError):
            self.integrante.atividades.add(self.ativ_esporte)

    def test_remove_atividades_automaticamente_ao_sair_do_setor(self):
        self.integrante.setores.add(self.setor_esporte)
        self.integrante.atividades.add(self.ativ_artes, self.ativ_esporte, self.ativ_mista)

        resp = self.client.patch(
            f'/api/integrantes/{self.integrante.id}/',
            {'setores': [self.setor_esporte.id]},
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

        atividades_restantes = set(self.integrante.atividades.all())
        self.assertNotIn(self.ativ_artes, atividades_restantes)
        self.assertIn(self.ativ_esporte, atividades_restantes)
        self.assertIn(self.ativ_mista, atividades_restantes)

    # --- Regras de Negócio (Evento x Presença por Setor) ---

    def test_evento_sem_setor_permite_todos_participantes(self):
        ativ_sem_setor = Atividade.objects.create(nome='Confraternização Geral')

        integrante_esporte = Integrante.objects.create(
            nome='Carlos Souza',
            data_aniversario=date(1998, 8, 20),
            email='carlos@integra.com',
        )
        integrante_esporte.setores.add(self.setor_esporte)

        integrante_sem_setor = Integrante.objects.create(
            nome='Beatriz Lima',
            data_aniversario=date(1999, 3, 10),
            email='beatriz@integra.com',
        )

        todos_ids = [self.integrante.id, integrante_esporte.id, integrante_sem_setor.id]
        payload = {
            'atividade': ativ_sem_setor.id,
            'data': str(date(2026, 12, 22)),
            'horario': '18:00:00',
            'presentes': todos_ids,
        }
        resp = self.client.post('/api/eventos/', payload, format='json')
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(set(resp.data['presentes']), set(todos_ids))

    def test_evento_com_setor_bloqueia_participante_de_outro_setor(self):
        integrante_esporte = Integrante.objects.create(
            nome='Carlos Souza',
            data_aniversario=date(1998, 8, 20),
            email='carlos@integra.com',
        )
        integrante_esporte.setores.add(self.setor_esporte)

        payload = {
            'atividade': self.ativ_artes.id,
            'data': str(date(2026, 12, 23)),
            'horario': '10:00:00',
            'presentes': [integrante_esporte.id],
        }
        resp = self.client.post('/api/eventos/', payload, format='json')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('presentes', resp.data)
        self.assertEqual(Evento.objects.count(), 0)

    def test_evento_com_setor_permite_participante_do_setor(self):
        payload = {
            'atividade': self.ativ_artes.id,
            'data': str(date(2026, 12, 24)),
            'horario': '09:00:00',
            'presentes': [self.integrante.id],
        }
        resp = self.client.post('/api/eventos/', payload, format='json')
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertIn(self.integrante.id, resp.data['presentes'])

    # --- Filtros e Busca ---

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