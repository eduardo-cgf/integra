from datetime import date
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import ProtectedError
from rest_framework import status

from integra.models import Integrante, MembroSetor
from .base import BaseIntegraAPITestCase


class CrudEFiltrosAPITest(BaseIntegraAPITestCase):
    def test_crud_setor(self):
        admin_user = User.objects.create_superuser('admin_test', 'admin@integra.org', 'senha123')
        self.client.force_authenticate(user=admin_user)

        resp_post = self.client.post(
            self.api_url('/setores/'),
            {'nome': 'Comunicação', 'descricao': 'Redes sociais e divulgação', 'is_diretoria': False},
            format='json',
        )
        self.assertEqual(resp_post.status_code, status.HTTP_201_CREATED)
        setor_id = resp_post.data['id']

        resp_patch = self.client.patch(
            self.api_url(f'/setores/{setor_id}/'),
            {'descricao': 'Comunicação interna e externa'},
            format='json',
        )
        self.assertEqual(resp_patch.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_patch.data['descricao'], 'Comunicação interna e externa')

        resp_del = self.client.delete(self.api_url(f'/setores/{setor_id}/'))
        self.assertEqual(resp_del.status_code, status.HTTP_204_NO_CONTENT)

    def test_crud_cargo_e_protecao_quando_em_uso(self):
        admin_user = User.objects.create_superuser('admin_cargo', 'cargo@integra.org', 'senha123')
        self.client.force_authenticate(user=admin_user)

        resp_post = self.client.post(
            self.api_url('/cargos/'),
            {
                'nome': 'Secretaria',
                'ordem': 5,
                'descricao': 'Apoio administrativo',
                'pode_gerenciar_usuarios': True,
            },
            format='json',
        )
        self.assertEqual(resp_post.status_code, status.HTTP_201_CREATED)
        cargo_id = resp_post.data['id']

        resp_patch = self.client.patch(
            self.api_url(f'/cargos/{cargo_id}/'),
            {'descricao': 'Apoio geral'},
            format='json',
        )
        self.assertEqual(resp_patch.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_patch.data['descricao'], 'Apoio geral')

        resp_del = self.client.delete(self.api_url(f'/cargos/{cargo_id}/'))
        self.assertEqual(resp_del.status_code, status.HTTP_204_NO_CONTENT)

        # Cargo vinculado a MembroSetor não pode ser apagado (on_delete=PROTECT)
        with transaction.atomic(), self.assertRaises(ProtectedError):
            self.cargo_trab.delete()

    def test_busca_e_filtro_integrantes(self):
        outro = Integrante.objects.create(
            organizacao=self.org,
            nome='Carlos Souza',
            data_aniversario=date(1998, 8, 20),
            email='carlos@integra.com',
        )
        MembroSetor.objects.create(
            integrante=outro,
            setor=self.setor_esporte,
            cargo=self.cargo_trab,
        )

        resp_search = self.client.get(self.api_url('/integrantes/?search=Ana'))
        self.assertEqual(resp_search.status_code, status.HTTP_200_OK)
        itens_search = self.results(resp_search.data)
        self.assertEqual(len(itens_search), 1)
        self.assertEqual(itens_search[0]['nome'], 'Ana Silva')

        resp_filter = self.client.get(self.api_url(f'/integrantes/?setores={self.setor_esporte.id}'))
        self.assertEqual(resp_filter.status_code, status.HTTP_200_OK)
        itens_filter = self.results(resp_filter.data)
        self.assertEqual(len(itens_filter), 1)
        self.assertEqual(itens_filter[0]['nome'], 'Carlos Souza')

    def test_permite_multiplos_integrantes_sem_email(self):
        r1 = self.client.post(
            self.api_url('/integrantes/'),
            {'nome': 'Sem Email 1', 'data_aniversario': '2002-01-10', 'email': ''},
            format='json',
        )
        r2 = self.client.post(
            self.api_url('/integrantes/'),
            {'nome': 'Sem Email 2', 'data_aniversario': '2003-02-15', 'email': ''},
            format='json',
        )
        self.assertEqual(r1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(r2.status_code, status.HTTP_201_CREATED)

    def test_campos_opcionais_aniversario_e_horario(self):
        r_int = self.client.post(
            self.api_url('/integrantes/'),
            {'nome': 'Sem Aniversário', 'data_aniversario': None},
            format='json',
        )
        self.assertEqual(r_int.status_code, status.HTTP_201_CREATED)

        r_ev = self.client.post(
            self.api_url('/eventos/'),
            {'atividade': self.ativ_artes.id, 'data': '2026-12-30', 'horario': None},
            format='json',
        )
        self.assertEqual(r_ev.status_code, status.HTTP_201_CREATED)