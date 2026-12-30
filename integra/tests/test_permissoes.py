from django.contrib.auth.models import User
from rest_framework import status

from integra.models import Cargo, Integrante, MembroSetor
from .base import BaseIntegraAPITestCase


class PermissoesECargosAPITest(BaseIntegraAPITestCase):
    def setUp(self):
        super().setUp()
        self.cargo_admin_custom = Cargo.objects.create(
            organizacao=self.org,
            nome='Presidente',
            slug='presidente',
            ordem=3,
            is_admin_geral=True,
        )
        self.cargo_gestor_usr = Cargo.objects.create(
            organizacao=self.org,
            nome='Secretaria',
            slug='secretaria',
            ordem=4,
            pode_gerenciar_usuarios=True,
        )

        self.user_dir, self.int_dir = self.criar_usuario_com_vinculos(
            'diretora', 'Maria Diretoria', [(self.setor_diretoria, self.cargo_trab)]
        )
        self.user_admin_custom, _ = self.criar_usuario_com_vinculos(
            'presidente', 'Paulo Presidente', [(self.setor_artes, self.cargo_admin_custom)]
        )
        self.user_coord_artes, self.int_coord_artes = self.criar_usuario_com_vinculos(
            'coord_artes', 'João Coord Artes', [(self.setor_artes, self.cargo_coord)]
        )
        self.user_trab_artes, self.int_trab_artes = self.criar_usuario_com_vinculos(
            'trab_artes', 'Pedro Trab Artes', [(self.setor_artes, self.cargo_trab)]
        )
        self.user_gestor_usr, _ = self.criar_usuario_com_vinculos(
            'secretaria', 'Sofia Secretaria', [(self.setor_artes, self.cargo_gestor_usr)]
        )
        self.user_super = User.objects.create_superuser('super_test', 'super@integra.com', 'senha123')

    def test_api_me_flags_por_perfil(self):
        self.client.force_authenticate(user=self.user_dir)
        me_dir = self.client.get(self.api_url('/me/')).data
        self.assertTrue(me_dir['is_admin'])
        self.assertTrue(me_dir['pode_gerenciar_atividades'])
        self.assertTrue(me_dir['pode_gerenciar_abas'])
        self.assertTrue(me_dir['pode_gerenciar_usuarios'])

        self.client.force_authenticate(user=self.user_admin_custom)
        me_pres = self.client.get(self.api_url('/me/')).data
        self.assertTrue(me_pres['is_admin'])

        self.client.force_authenticate(user=self.user_coord_artes)
        me_coord = self.client.get(self.api_url('/me/')).data
        self.assertFalse(me_coord['is_admin'])
        self.assertTrue(me_coord['pode_gerenciar_atividades'])
        self.assertTrue(me_coord['pode_gerenciar_abas'])
        self.assertFalse(me_coord['pode_gerenciar_usuarios'])
        self.assertEqual(me_coord['setores_gerencia_atividades'], [self.setor_artes.id])

        self.client.force_authenticate(user=self.user_gestor_usr)
        me_sec = self.client.get(self.api_url('/me/')).data
        self.assertFalse(me_sec['is_admin'])
        self.assertTrue(me_sec['pode_gerenciar_usuarios'])

        self.client.force_authenticate(user=self.user_trab_artes)
        me_trab = self.client.get(self.api_url('/me/')).data
        self.assertFalse(me_trab['is_admin'])
        self.assertFalse(me_trab['pode_gerenciar_atividades'])
        self.assertFalse(me_trab['pode_gerenciar_abas'])
        self.assertFalse(me_trab['pode_gerenciar_usuarios'])

        self.client.force_authenticate(user=self.user_super)
        me_sup = self.client.get(self.api_url('/me/')).data
        self.assertTrue(me_sup['is_superuser'])
        self.assertTrue(me_sup['is_admin'])
        self.assertTrue(me_sup['pode_gerenciar_abas'])

    def test_setor_e_cargo_escrita_apenas_admin(self):
        for usuario in (self.user_trab_artes, self.user_coord_artes):
            self.client.force_authenticate(user=usuario)
            self.assertEqual(self.client.get(self.api_url('/setores/')).status_code, status.HTTP_200_OK)
            self.assertEqual(
                self.client.post(self.api_url('/setores/'), {'nome': 'Música'}, format='json').status_code,
                status.HTTP_403_FORBIDDEN,
            )
            self.assertEqual(
                self.client.patch(
                    self.api_url(f'/setores/{self.setor_artes.id}/'),
                    {'descricao': 'x'},
                    format='json',
                ).status_code,
                status.HTTP_403_FORBIDDEN,
            )
            self.assertEqual(
                self.client.post(
                    self.api_url('/cargos/'),
                    {'nome': 'Inválido'},
                    format='json',
                ).status_code,
                status.HTTP_403_FORBIDDEN,
            )

        for admin_u in (self.user_dir, self.user_admin_custom):
            self.client.force_authenticate(user=admin_u)
            resp = self.client.post(
                self.api_url('/setores/'),
                {'nome': f'Setor {admin_u.username}'},
                format='json',
            )
            self.assertEqual(resp.status_code, status.HTTP_201_CREATED)

    def test_config_organizacao_escrita_apenas_admin(self):
        self.client.force_authenticate(user=self.user_trab_artes)
        self.assertEqual(self.client.get(self.api_url('/config/')).status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.client.patch(
                self.api_url('/config/'),
                {'tagline': 'Sem permissão'},
                format='json',
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.client.force_authenticate(user=self.user_dir)
        resp = self.client.patch(
            self.api_url('/config/'),
            {'tagline': 'Nova frase!'},
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['tagline'], 'Nova frase!')

    def test_vinculos_e_cargos_apenas_admin(self):
        self.client.force_authenticate(user=self.user_coord_artes)
        resp_negado = self.client.patch(
            self.api_url(f'/integrantes/{self.int_trab_artes.id}/'),
            {'vinculos': [{'setor': self.setor_artes.id, 'cargo': self.cargo_coord.id}]},
            format='json',
        )
        self.assertEqual(resp_negado.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.user_dir)
        resp_ok = self.client.patch(
            self.api_url(f'/integrantes/{self.int_trab_artes.id}/'),
            {'vinculos': [{'setor': self.setor_artes.id, 'cargo': self.cargo_coord.id}]},
            format='json',
        )
        self.assertEqual(resp_ok.status_code, status.HTTP_200_OK)
        self.assertTrue(
            MembroSetor.objects.filter(
                integrante=self.int_trab_artes,
                setor=self.setor_artes,
                cargo=self.cargo_coord,
            ).exists()
        )

    def test_atividade_permissoes_trabalhador_coordenador_e_admin(self):
        # Trabalhador bloqueado
        self.client.force_authenticate(user=self.user_trab_artes)
        self.assertEqual(
            self.client.post(
                self.api_url('/atividades/'),
                {'nome': 'X', 'setores': [self.setor_artes.id]},
                format='json',
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Coordenador de Artes: ok no próprio setor, bloqueado fora e aberta
        self.client.force_authenticate(user=self.user_coord_artes)
        r_artes = self.client.post(
            self.api_url('/atividades/'),
            {'nome': 'Oficina de Pintura', 'setores': [self.setor_artes.id]},
            format='json',
        )
        self.assertEqual(r_artes.status_code, status.HTTP_201_CREATED)

        self.assertEqual(
            self.client.post(
                self.api_url('/atividades/'),
                {'nome': 'Futebol', 'setores': [self.setor_esporte.id]},
                format='json',
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.post(
                self.api_url('/atividades/'),
                {'nome': 'Geral', 'setores': []},
                format='json',
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.patch(
                self.api_url(f'/atividades/{self.ativ_esporte.id}/'),
                {'nome': 'Inválido'},
                format='json',
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Admin pode criar atividade aberta e editar qualquer setor
        self.client.force_authenticate(user=self.user_dir)
        r_aberta = self.client.post(
            self.api_url('/atividades/'),
            {'nome': 'Encontro Geral', 'setores': []},
            format='json',
        )
        self.assertEqual(r_aberta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            self.client.patch(
                self.api_url(f'/atividades/{self.ativ_esporte.id}/'),
                {'descricao': 'Atualizada pela Administração'},
                format='json',
            ).status_code,
            status.HTTP_200_OK,
        )

    def test_usuarios_permissoes_e_vinculo_1_para_1_por_org(self):
        for usuario in (self.user_trab_artes, self.user_coord_artes):
            self.client.force_authenticate(user=usuario)
            self.assertEqual(
                self.client.get(self.api_url('/usuarios/')).status_code,
                status.HTTP_403_FORBIDDEN,
            )

        # Cargo custom com pode_gerenciar_usuarios=True consegue listar
        self.client.force_authenticate(user=self.user_gestor_usr)
        self.assertEqual(
            self.client.get(self.api_url('/usuarios/')).status_code,
            status.HTTP_200_OK,
        )

        self.client.force_authenticate(user=self.user_dir)

        # Sem senha -> 400
        self.assertEqual(
            self.client.post(
                self.api_url('/usuarios/'),
                {'username': 'sem_senha', 'integrante_id': self.integrante.id},
                format='json',
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        # Sem integrante_id -> 400
        self.assertEqual(
            self.client.post(
                self.api_url('/usuarios/'),
                {'username': 'sem_integrante', 'password': 'senha123'},
                format='json',
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        # Cria usuário vinculado à Ana Silva
        r_create = self.client.post(
            self.api_url('/usuarios/'),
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
            self.api_url('/usuarios/'),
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
            self.client.delete(self.api_url(f'/usuarios/{self.user_dir.id}/')).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        # Excluir usuário NÃO apaga o integrante (apenas desvincula)
        self.assertEqual(
            self.client.delete(self.api_url(f'/usuarios/{novo_user_id}/')).status_code,
            status.HTTP_204_NO_CONTENT,
        )
        self.integrante.refresh_from_db()
        self.assertIsNone(self.integrante.usuario)
        self.assertTrue(Integrante.objects.filter(pk=self.integrante.id).exists())