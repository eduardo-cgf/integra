from django.contrib.auth.models import User
from rest_framework import status

from integra.models import CargoSetor, Integrante, MembroSetor
from .base import BaseIntegraAPITestCase


class PermissoesECargosAPITest(BaseIntegraAPITestCase):
    def setUp(self):
        super().setUp()
        self.user_dir, self.int_dir = self.criar_usuario_com_vinculos(
            'diretora', 'Maria Diretoria', [(self.setor_diretoria, CargoSetor.TRABALHADOR)]
        )
        self.user_coord_artes, self.int_coord_artes = self.criar_usuario_com_vinculos(
            'coord_artes', 'João Coord Artes', [(self.setor_artes, CargoSetor.COORDENADOR)]
        )
        self.user_trab_artes, self.int_trab_artes = self.criar_usuario_com_vinculos(
            'trab_artes', 'Pedro Trab Artes', [(self.setor_artes, CargoSetor.TRABALHADOR)]
        )
        self.user_super = User.objects.create_superuser('super_test', 'super@integra.com', 'senha123')

    def test_api_me_flags_por_perfil(self):
        self.client.force_authenticate(user=self.user_dir)
        me_dir = self.client.get('/api/me/').data
        self.assertTrue(me_dir['is_diretoria'])
        self.assertFalse(me_dir['is_coordenador'])
        self.assertTrue(me_dir['pode_gerenciar_abas'])

        self.client.force_authenticate(user=self.user_coord_artes)
        me_coord = self.client.get('/api/me/').data
        self.assertFalse(me_coord['is_diretoria'])
        self.assertTrue(me_coord['is_coordenador'])
        self.assertTrue(me_coord['pode_gerenciar_abas'])

        self.client.force_authenticate(user=self.user_trab_artes)
        me_trab = self.client.get('/api/me/').data
        self.assertFalse(me_trab['is_diretoria'])
        self.assertFalse(me_trab['is_coordenador'])
        self.assertFalse(me_trab['pode_gerenciar_abas'])

        self.client.force_authenticate(user=self.user_super)
        me_sup = self.client.get('/api/me/').data
        self.assertTrue(me_sup['is_diretoria'])
        self.assertTrue(me_sup['pode_gerenciar_abas'])

    def test_setor_escrita_apenas_diretoria(self):
        for usuario in (self.user_trab_artes, self.user_coord_artes):
            self.client.force_authenticate(user=usuario)
            self.assertEqual(self.client.get('/api/setores/').status_code, status.HTTP_200_OK)
            self.assertEqual(
                self.client.post('/api/setores/', {'nome': 'Música'}, format='json').status_code,
                status.HTTP_403_FORBIDDEN,
            )
            self.assertEqual(
                self.client.patch(f'/api/setores/{self.setor_artes.id}/', {'descricao': 'x'}, format='json').status_code,
                status.HTTP_403_FORBIDDEN,
            )

        self.client.force_authenticate(user=self.user_dir)
        resp = self.client.post('/api/setores/', {'nome': 'Música'}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)

    def test_vinculos_e_cargos_apenas_diretoria(self):
        self.client.force_authenticate(user=self.user_coord_artes)
        resp_negado = self.client.patch(
            f'/api/integrantes/{self.int_trab_artes.id}/',
            {'vinculos': [{'setor': self.setor_artes.id, 'cargo': CargoSetor.COORDENADOR}]},
            format='json',
        )
        self.assertEqual(resp_negado.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.user_dir)
        resp_ok = self.client.patch(
            f'/api/integrantes/{self.int_trab_artes.id}/',
            {'vinculos': [{'setor': self.setor_artes.id, 'cargo': CargoSetor.COORDENADOR}]},
            format='json',
        )
        self.assertEqual(resp_ok.status_code, status.HTTP_200_OK)
        self.assertTrue(
            MembroSetor.objects.filter(
                integrante=self.int_trab_artes,
                setor=self.setor_artes,
                cargo=CargoSetor.COORDENADOR,
            ).exists()
        )

    def test_atividade_permissoes_trabalhador_coordenador_e_diretoria(self):
        # Trabalhador bloqueado
        self.client.force_authenticate(user=self.user_trab_artes)
        self.assertEqual(
            self.client.post(
                '/api/atividades/',
                {'nome': 'X', 'setores': [self.setor_artes.id]},
                format='json',
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Coordenador de Artes: ok no próprio setor, bloqueado fora e aberta
        self.client.force_authenticate(user=self.user_coord_artes)
        r_artes = self.client.post(
            '/api/atividades/',
            {'nome': 'Oficina de Pintura', 'setores': [self.setor_artes.id]},
            format='json',
        )
        self.assertEqual(r_artes.status_code, status.HTTP_201_CREATED)

        self.assertEqual(
            self.client.post(
                '/api/atividades/',
                {'nome': 'Futebol', 'setores': [self.setor_esporte.id]},
                format='json',
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.post(
                '/api/atividades/',
                {'nome': 'Geral', 'setores': []},
                format='json',
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.patch(
                f'/api/atividades/{self.ativ_esporte.id}/',
                {'nome': 'Inválido'},
                format='json',
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Diretoria pode criar atividade aberta e editar qualquer setor
        self.client.force_authenticate(user=self.user_dir)
        r_aberta = self.client.post(
            '/api/atividades/',
            {'nome': 'Encontro Geral', 'setores': []},
            format='json',
        )
        self.assertEqual(r_aberta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            self.client.patch(
                f'/api/atividades/{self.ativ_esporte.id}/',
                {'descricao': 'Atualizada pela Diretoria'},
                format='json',
            ).status_code,
            status.HTTP_200_OK,
        )

    def test_usuarios_apenas_diretoria_e_vinculo_1_para_1(self):
        for usuario in (self.user_trab_artes, self.user_coord_artes):
            self.client.force_authenticate(user=usuario)
            self.assertEqual(self.client.get('/api/usuarios/').status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.user_dir)

        # Sem senha -> 400
        self.assertEqual(
            self.client.post('/api/usuarios/', {'username': 'sem_senha'}, format='json').status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        # Cria usuário vinculado à Ana Silva
        r_create = self.client.post(
            '/api/usuarios/',
            {
                'username': 'ana_login',
                'email': 'ana@integra.com',
                'password': 'senha123',
                'integrante_id': self.integrante.id,
            },
            format='json',
        )
        self.assertEqual(r_create.status_code, status.HTTP_201_CREATED)
        self.assertEqual(r_create.data['integrante_nome'], 'Ana Silva')
        novo_user_id = r_create.data['id']

        # Não permite segundo usuário no mesmo integrante
        r_dup = self.client.post(
            '/api/usuarios/',
            {
                'username': 'ana_login_2',
                'password': 'senha123',
                'integrante_id': self.integrante.id,
            },
            format='json',
        )
        self.assertEqual(r_dup.status_code, status.HTTP_400_BAD_REQUEST)

        # Não permite excluir o próprio usuário logado
        self.assertEqual(
            self.client.delete(f'/api/usuarios/{self.user_dir.id}/').status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        # Excluir usuário NÃO apaga o integrante (apenas desvincula)
        self.assertEqual(
            self.client.delete(f'/api/usuarios/{novo_user_id}/').status_code,
            status.HTTP_204_NO_CONTENT,
        )
        self.integrante.refresh_from_db()
        self.assertIsNone(self.integrante.usuario)
        self.assertTrue(Integrante.objects.filter(pk=self.integrante.id).exists())