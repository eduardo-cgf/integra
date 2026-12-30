from rest_framework import status

from integra.models import AbaPersonalizada
from .base import BaseIntegraAPITestCase


class AbasPersonalizadasAPITest(BaseIntegraAPITestCase):
    def setUp(self):
        super().setUp()
        self.user_dir, _ = self.criar_usuario_com_vinculos(
            'diretora', 'Maria Dir', [(self.setor_diretoria, self.cargo_trab)]
        )
        self.user_coord_artes, _ = self.criar_usuario_com_vinculos(
            'coord_artes', 'João Coord Artes', [(self.setor_artes, self.cargo_coord)]
        )
        self.user_trab_artes, _ = self.criar_usuario_com_vinculos(
            'trab_artes', 'Pedro Trab Artes', [(self.setor_artes, self.cargo_trab)]
        )
        # Armadilha da regra E: Trabalhador em Artes + Coordenador em Esporte
        self.user_misto, _ = self.criar_usuario_com_vinculos(
            'misto',
            'Lucas Misto',
            [
                (self.setor_artes, self.cargo_trab),
                (self.setor_esporte, self.cargo_coord),
            ],
        )
        self.user_esporte, _ = self.criar_usuario_com_vinculos(
            'trab_esporte', 'Carla Esporte', [(self.setor_esporte, self.cargo_trab)]
        )

    def _ids_visiveis(self, user):
        self.client.force_authenticate(user=user)
        resp = self.client.get(self.api_url('/abas/'))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        return {item['id'] for item in self.results(resp.data)}

    def test_regra_e_cargo_e_setor_no_mesmo_vinculo(self):
        self.client.force_authenticate(user=self.user_dir)
        resp = self.client.post(
            self.api_url('/abas/'),
            {
                'nome': 'Coordenação de Artes',
                'tipo': 'CONTEUDO',
                'cargos_permitidos': [self.cargo_coord.id],
                'setores_permitidos': [self.setor_artes.id],
            },
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        aba_id = resp.data['id']

        self.assertIn(aba_id, self._ids_visiveis(self.user_dir))
        self.assertTrue(self.client.get(self.api_url(f'/abas/{aba_id}/')).data['pode_editar'])

        self.assertIn(aba_id, self._ids_visiveis(self.user_coord_artes))
        self.assertEqual(self.client.get(self.api_url(f'/abas/{aba_id}/')).status_code, status.HTTP_200_OK)

        # Trabalhador de Artes + Coordenador de Esporte NÃO deve entrar
        for bloqueado in (self.user_misto, self.user_trab_artes, self.user_esporte):
            self.assertNotIn(aba_id, self._ids_visiveis(bloqueado))
            self.assertEqual(
                self.client.get(self.api_url(f'/abas/{aba_id}/')).status_code,
                status.HTTP_404_NOT_FOUND,
            )

    def test_somente_cargo_somente_setor_e_publica(self):
        self.client.force_authenticate(user=self.user_dir)
        aba_coords = self.client.post(
            self.api_url('/abas/'),
            {'nome': 'Coordenadores', 'cargos_permitidos': [self.cargo_coord.id]},
            format='json',
        ).data['id']
        aba_artes = self.client.post(
            self.api_url('/abas/'),
            {'nome': 'Setor Artes', 'setores_permitidos': [self.setor_artes.id]},
            format='json',
        ).data['id']
        aba_pub = self.client.post(
            self.api_url('/abas/'),
            {'nome': 'Avisos Gerais', 'acesso_publico': True},
            format='json',
        ).data['id']

        self.assertEqual(self._ids_visiveis(self.user_coord_artes), {aba_coords, aba_artes, aba_pub})
        self.assertEqual(self._ids_visiveis(self.user_misto), {aba_coords, aba_artes, aba_pub})
        self.assertEqual(self._ids_visiveis(self.user_trab_artes), {aba_artes, aba_pub})
        self.assertEqual(self._ids_visiveis(self.user_esporte), {aba_pub})

    def test_somente_admin_e_trava_para_coordenador(self):
        self.client.force_authenticate(user=self.user_coord_artes)
        self.assertEqual(
            self.client.post(
                self.api_url('/abas/'),
                {'nome': 'Secreta', 'somente_admin': True},
                format='json',
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.client.force_authenticate(user=self.user_dir)
        aba_id = self.client.post(
            self.api_url('/abas/'),
            {'nome': 'Painel Diretoria', 'somente_admin': True},
            format='json',
        ).data['id']

        self.assertIn(aba_id, self._ids_visiveis(self.user_dir))
        self.assertNotIn(aba_id, self._ids_visiveis(self.user_coord_artes))
        self.assertNotIn(aba_id, self._ids_visiveis(self.user_trab_artes))

    def test_criacao_edicao_e_exclusao_aba(self):
        self.client.force_authenticate(user=self.user_trab_artes)
        self.assertEqual(
            self.client.post(
                self.api_url('/abas/'),
                {'nome': 'Negada', 'acesso_publico': True},
                format='json',
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.client.force_authenticate(user=self.user_coord_artes)
        resp = self.client.post(
            self.api_url('/abas/'),
            {'nome': 'Escala Teatro', 'acesso_publico': True},
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        aba_id = resp.data['id']

        # Criador edita a própria aba
        self.assertEqual(
            self.client.patch(
                self.api_url(f'/abas/{aba_id}/'),
                {'descricao': 'Atualizada'},
                format='json',
            ).status_code,
            status.HTTP_200_OK,
        )

        # Outro coordenador NÃO edita/exclui aba alheia
        self.client.force_authenticate(user=self.user_misto)
        self.assertEqual(
            self.client.patch(
                self.api_url(f'/abas/{aba_id}/'),
                {'nome': 'Hack'},
                format='json',
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.delete(self.api_url(f'/abas/{aba_id}/')).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Admin edita e exclui qualquer aba
        self.client.force_authenticate(user=self.user_dir)
        self.assertEqual(
            self.client.patch(
                self.api_url(f'/abas/{aba_id}/'),
                {'descricao': 'Revisada'},
                format='json',
            ).status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            self.client.delete(self.api_url(f'/abas/{aba_id}/')).status_code,
            status.HTTP_204_NO_CONTENT,
        )

    def test_aba_inativa_oculta_para_comuns(self):
        self.client.force_authenticate(user=self.user_dir)
        aba_id = self.client.post(
            self.api_url('/abas/'),
            {'nome': 'Rascunho', 'acesso_publico': True, 'ativa': False},
            format='json',
        ).data['id']

        self.assertIn(aba_id, self._ids_visiveis(self.user_dir))
        self.assertNotIn(aba_id, self._ids_visiveis(self.user_trab_artes))

    def test_validacoes_e_slug_unico(self):
        self.client.force_authenticate(user=self.user_dir)

        # Sem nenhuma regra de acesso -> 400
        self.assertEqual(
            self.client.post(self.api_url('/abas/'), {'nome': 'Sem Regra'}, format='json').status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        # URL inválida -> 400
        self.assertEqual(
            self.client.post(
                self.api_url('/abas/'),
                {
                    'nome': 'Link Ruim',
                    'tipo': 'LINK',
                    'acesso_publico': True,
                    'configuracoes': {'url_externa': 'ftp://x.com'},
                },
                format='json',
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        # Cargo inexistente -> 400
        self.assertEqual(
            self.client.post(
                self.api_url('/abas/'),
                {'nome': 'Cargo Ruim', 'cargos_permitidos': [999999]},
                format='json',
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        # Slugs únicos para nomes repetidos dentro da mesma organização
        a1 = self.client.post(
            self.api_url('/abas/'),
            {'nome': 'Escala', 'acesso_publico': True},
            format='json',
        ).data
        a2 = self.client.post(
            self.api_url('/abas/'),
            {'nome': 'Escala', 'acesso_publico': True},
            format='json',
        ).data
        self.assertNotEqual(a1['slug'], a2['slug'])
        self.assertEqual(AbaPersonalizada.objects.filter(organizacao=self.org).count(), 2)