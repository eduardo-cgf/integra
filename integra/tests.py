from datetime import date
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Setor, Atividade, Integrante, Evento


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

        self.setor_ti = Setor.objects.create(nome='TI', descricao='Tecnologia')
        self.setor_rh = Setor.objects.create(nome='RH', descricao='Recursos Humanos')

        self.ativ_ti = Atividade.objects.create(nome='Reunião de Sprint')
        self.ativ_ti.setores.add(self.setor_ti)

        self.ativ_rh = Atividade.objects.create(nome='Integração de Novos')
        self.ativ_rh.setores.add(self.setor_rh)

        self.ativ_mista = Atividade.objects.create(nome='Workshop Geral')
        self.ativ_mista.setores.add(self.setor_ti, self.setor_rh)

        self.integrante = Integrante.objects.create(
            nome='Ana Silva',
            data_aniversario=date(2000, 5, 15),
            email='ana@integra.com',
            celular='62999990000',
        )
        self.integrante.setores.add(self.setor_ti)

    # --- CRUD básico ---

    def test_crud_setor(self):
        # Create
        resp_post = self.client.post('/api/setores/', {'nome': 'Financeiro'}, format='json')
        self.assertEqual(resp_post.status_code, status.HTTP_201_CREATED)
        setor_id = resp_post.data['id']

        # Update (PATCH)
        resp_patch = self.client.patch(
            f'/api/setores/{setor_id}/',
            {'descricao': 'Contas e orçamento'},
            format='json',
        )
        self.assertEqual(resp_patch.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_patch.data['descricao'], 'Contas e orçamento')

        # Delete
        resp_del = self.client.delete(f'/api/setores/{setor_id}/')
        self.assertEqual(resp_del.status_code, status.HTTP_204_NO_CONTENT)

    def test_criar_evento_e_registrar_presenca(self):
        payload = {
            'atividade': self.ativ_ti.id,
            'data': str(date(2026, 12, 20)),
            'horario': '14:00:00',
            'presentes': [self.integrante.id],
        }
        resp = self.client.post('/api/eventos/', payload, format='json')
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertIn(self.integrante.id, resp.data['presentes'])

    # --- Regras de Negócio (Setor x Atividade) ---

    def test_permite_inscricao_em_atividade_do_proprio_setor(self):
        resp = self.client.patch(
            f'/api/integrantes/{self.integrante.id}/',
            {'atividades': [self.ativ_ti.id]},
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn(self.ativ_ti, self.integrante.atividades.all())

    def test_bloqueia_inscricao_em_atividade_de_outro_setor_via_api(self):
        resp = self.client.patch(
            f'/api/integrantes/{self.integrante.id}/',
            {'atividades': [self.ativ_rh.id]},
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('atividades', resp.data)

    def test_bloqueia_inscricao_em_atividade_de_outro_setor_via_orm(self):
        with self.assertRaises(ValidationError):
            self.integrante.atividades.add(self.ativ_rh)

    def test_remove_atividades_automaticamente_ao_sair_do_setor(self):
        # Integrante entra também no RH e se inscreve em atividades de TI, RH e mista
        self.integrante.setores.add(self.setor_rh)
        self.integrante.atividades.add(self.ativ_ti, self.ativ_rh, self.ativ_mista)

        # Sai do setor de TI via API (mantém apenas RH)
        resp = self.client.patch(
            f'/api/integrantes/{self.integrante.id}/',
            {'setores': [self.setor_rh.id]},
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

        atividades_restantes = set(self.integrante.atividades.all())
        self.assertNotIn(self.ativ_ti, atividades_restantes)  # Removida automaticamente
        self.assertIn(self.ativ_rh, atividades_restantes)     # Mantida
        self.assertIn(self.ativ_mista, atividades_restantes)  # Mantida (também é do RH)

    # --- Regras de Negócio (Evento x Presença por Setor) ---

    def test_evento_sem_setor_permite_todos_participantes(self):
        ativ_sem_setor = Atividade.objects.create(nome='Confraternização Geral')

        integrante_rh = Integrante.objects.create(
            nome='Carlos Souza',
            data_aniversario=date(1998, 8, 20),
            email='carlos@integra.com',
        )
        integrante_rh.setores.add(self.setor_rh)

        integrante_sem_setor = Integrante.objects.create(
            nome='Beatriz Lima',
            data_aniversario=date(1999, 3, 10),
            email='beatriz@integra.com',
        )

        todos_ids = [self.integrante.id, integrante_rh.id, integrante_sem_setor.id]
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
        integrante_rh = Integrante.objects.create(
            nome='Carlos Souza',
            data_aniversario=date(1998, 8, 20),
            email='carlos@integra.com',
        )
        integrante_rh.setores.add(self.setor_rh)

        payload = {
            'atividade': self.ativ_ti.id,
            'data': str(date(2026, 12, 23)),
            'horario': '10:00:00',
            'presentes': [integrante_rh.id],
        }
        resp = self.client.post('/api/eventos/', payload, format='json')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('presentes', resp.data)
        self.assertEqual(Evento.objects.count(), 0)

    def test_evento_com_setor_permite_participante_do_setor(self):
        payload = {
            'atividade': self.ativ_ti.id,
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
        outro.setores.add(self.setor_rh)

        # Busca por nome
        resp_search = self.client.get('/api/integrantes/?search=Ana')
        self.assertEqual(resp_search.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_search.data['count'], 1)
        self.assertEqual(resp_search.data['results'][0]['nome'], 'Ana Silva')

        # Filtro por setor
        resp_filter = self.client.get(f'/api/integrantes/?setores={self.setor_rh.id}')
        self.assertEqual(resp_filter.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_filter.data['count'], 1)
        self.assertEqual(resp_filter.data['results'][0]['nome'], 'Carlos Souza')