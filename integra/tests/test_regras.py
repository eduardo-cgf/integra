from datetime import date
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from rest_framework import status

from integra.models import Atividade, Evento, Integrante, MembroSetor
from .base import BaseIntegraAPITestCase


class RegrasNegocioTest(BaseIntegraAPITestCase):
    # --- Setor x Atividade ---

    def test_permite_inscricao_em_atividade_do_proprio_setor(self):
        resp = self.client.patch(
            self.api_url(f'/integrantes/{self.integrante.id}/'),
            {'atividades': [self.ativ_artes.id]},
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn(self.ativ_artes, self.integrante.atividades.all())

    def test_bloqueia_inscricao_em_atividade_de_outro_setor_via_api(self):
        resp = self.client.patch(
            self.api_url(f'/integrantes/{self.integrante.id}/'),
            {'atividades': [self.ativ_esporte.id]},
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('atividades', resp.data)

    def test_bloqueia_inscricao_em_atividade_de_outro_setor_via_orm(self):
        with self.assertRaises(ValidationError):
            self.integrante.atividades.add(self.ativ_esporte)

    def test_remove_atividades_automaticamente_ao_sair_do_setor(self):
        admin_user = User.objects.create_superuser(
            username='dir_test',
            email='dir@test.com',
            password='password123',
        )
        self.client.force_authenticate(user=admin_user)
        MembroSetor.objects.create(
            integrante=self.integrante,
            setor=self.setor_esporte,
            cargo=self.cargo_trab,
        )
        self.integrante.atividades.add(self.ativ_artes, self.ativ_esporte, self.ativ_mista)

        # Mantém Esporte e remove Artes
        resp = self.client.patch(
            self.api_url(f'/integrantes/{self.integrante.id}/'),
            {'vinculos': [{'setor': self.setor_esporte.id, 'cargo': self.cargo_trab.id}]},
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

        atividades_restantes = set(self.integrante.atividades.all())
        self.assertNotIn(self.ativ_artes, atividades_restantes)
        self.assertIn(self.ativ_esporte, atividades_restantes)
        self.assertIn(self.ativ_mista, atividades_restantes)

    def test_remove_atividades_ao_deletar_membro_setor_via_orm(self):
        MembroSetor.objects.create(
            integrante=self.integrante,
            setor=self.setor_esporte,
            cargo=self.cargo_trab,
        )
        self.integrante.atividades.add(self.ativ_artes, self.ativ_esporte, self.ativ_mista)

        MembroSetor.objects.filter(integrante=self.integrante, setor=self.setor_artes).delete()

        atividades_restantes = set(self.integrante.atividades.all())
        self.assertNotIn(self.ativ_artes, atividades_restantes)
        self.assertIn(self.ativ_esporte, atividades_restantes)
        self.assertIn(self.ativ_mista, atividades_restantes)

    # --- Evento x Presença por Setor ---

    def test_evento_sem_setor_permite_todos_participantes_da_org(self):
        ativ_sem_setor = Atividade.objects.create(
            organizacao=self.org,
            nome='Confraternização Geral',
        )

        integrante_esporte = Integrante.objects.create(
            organizacao=self.org,
            nome='Carlos Souza',
            data_aniversario=date(1998, 8, 20),
            email='carlos@integra.com',
        )
        MembroSetor.objects.create(
            integrante=integrante_esporte,
            setor=self.setor_esporte,
            cargo=self.cargo_trab,
        )

        integrante_sem_setor = Integrante.objects.create(
            organizacao=self.org,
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
        resp = self.client.post(self.api_url('/eventos/'), payload, format='json')
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(set(resp.data['presentes']), set(todos_ids))

    def test_evento_com_setor_bloqueia_participante_de_outro_setor(self):
        integrante_esporte = Integrante.objects.create(
            organizacao=self.org,
            nome='Carlos Souza',
            data_aniversario=date(1998, 8, 20),
            email='carlos@integra.com',
        )
        MembroSetor.objects.create(
            integrante=integrante_esporte,
            setor=self.setor_esporte,
            cargo=self.cargo_trab,
        )

        payload = {
            'atividade': self.ativ_artes.id,
            'data': str(date(2026, 12, 23)),
            'horario': '10:00:00',
            'presentes': [integrante_esporte.id],
        }
        resp = self.client.post(self.api_url('/eventos/'), payload, format='json')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('presentes', resp.data)
        self.assertEqual(Evento.objects.filter(organizacao=self.org).count(), 0)

    def test_evento_com_setor_permite_participante_do_setor(self):
        payload = {
            'atividade': self.ativ_artes.id,
            'data': str(date(2026, 12, 24)),
            'horario': '09:00:00',
            'presentes': [self.integrante.id],
        }
        resp = self.client.post(self.api_url('/eventos/'), payload, format='json')
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertIn(self.integrante.id, resp.data['presentes'])