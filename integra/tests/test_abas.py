from rest_framework import status

from integra.models import AbaPersonalizada, CargoSetor
from .base import BaseIntegraAPITestCase


class AbasPersonalizadasAPITest(BaseIntegraAPITestCase):
    def setUp(self):
        super().setUp()
        self.user_dir, _ = self.criar_usuario_com_vinculos(
            'diretora', 'Maria Dir', [(self.setor_diretoria, CargoSetor.TRABALHADOR)]
        )
        self.user_coord_artes, _ = self.criar_usuario_com_vinculos(
            'coord_artes', 'João Coord Artes', [(self.setor_artes, CargoSetor.COORDENADOR)]
        )
        self.user_trab_artes, _ = self.criar_usuario_com_vinculos(
            'trab_artes', 'Pedro Trab Artes', [(self.setor_artes, CargoSetor.TRABALHADOR)]
        )
        # Armadilha da regra E: Trabalhador em Artes + Coordenador em Esporte
        self.user_misto, _ = self.criar_usuario_com_vinculos(
            'misto',
            'Lucas Misto',
            [
                (self.setor_artes, CargoSetor.TRABALHADOR),
                (self.setor_esporte, CargoSetor.COORDENADOR),
            ],
        )
        self.user_esporte, _ = self.criar_usuario_com_vinculos(
            'trab_esporte', 'Carla Esporte', [(self.setor_esporte, CargoSetor.TRABALHADOR)]
        )

    def _ids_visiveis(self, user):
        self.client.force_authenticate(user=user)
        resp = self.client.get('/api/abas/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        return {item['id'] for item in resp.data['results']}

    def test_regra_e_cargo_e_setor_no_mesmo_vinculo(self):
        self.client.force_authenticate(user=self.user_dir)
        resp = self.client.post(
            '/api/abas/',
            {
                'nome': 'Coordenação de Artes',
                'tipo': 'CONTEUDO',
                'cargos_permitidos': ['COORDENADOR'],
                'setores_permitidos': [self.setor_artes.id],
            },
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        aba_id = resp.data['id']

        self.assertIn(aba_id, self._ids_visiveis(self.user_dir))
        self.assertTrue(self.client.get(f'/api/abas/{aba_id}/').data['pode_editar'])

        self.assertIn(aba_id, self._ids_visiveis(self.user_coord_artes))
        self.assertEqual(self.client.get(f'/api/abas/{aba_id}/').status_code, status.HTTP_200_OK)

        # Trabalhador de Artes + Coordenador de Esporte NÃO deve entrar
        for bloqueado in (self.user_misto, self.user_trab_artes, self.user_esporte):
            self.assertNotIn(aba_id, self._ids_visiveis(bloqueado))
            self.assertEqual(self.client.get(f'/api/abas/{aba_id}/').status_code, status.HTTP_404_NOT_FOUND)

    def test_somente_cargo_somente_setor_e_publica(self):
        self.client.force_authenticate(user=self.user_dir)
        aba_coords = self.client.post(
            '/api/abas/',
            {'nome': 'Coordenadores', 'cargos_permitidos': ['COORDENADOR']},
            format='json',
        ).data['id']
        aba_artes = self.client.post(
            '/api/abas/',
            {'nome': 'Setor Artes', 'setores_permitidos': [self.setor_artes.id]},
            format='json',
        ).data['id']
        aba_pub = self.client.post(
            '/api/abas/',
            {'nome': 'Avisos Gerais', 'acesso_publico': True},
            format='json',
        ).data['id']

        self.assertEqual(self._ids_visiveis(self.user_coord_artes), {aba_coords, aba_artes, aba_pub})
        self.assertEqual(self._ids_visiveis(self.user_misto), {aba_coords, aba_artes, aba_pub})
        self.assertEqual(self._ids_visiveis(self.user_trab_artes), {aba_artes, aba_pub})
        self.assertEqual(self._ids_visiveis(self.user_esporte), {aba_pub})

    def test_somente_diretoria_e_trava_para_coordenador(self):
        self.client.force_authenticate(user=self.user_coord_artes)
        self.assertEqual(
            self.client.post(
                '/api/abas/',
                {'nome': 'Secreta', 'somente_cargos_permitidos': True},
                format='json',
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.client.force_authenticate(user=self.user_dir)
        aba_id = self.client.post(
            '/api/abas/',
            {'nome': 'Painel Diretoria', 'somente_cargos_permitidos': True},
            format='json',
        ).data['id']

        self.assertIn(aba_id, self._ids_visiveis(self.user_dir))
        self.assertNotIn(aba_id, self._ids_visiveis(self.user_coord_artes))
        self.assertNotIn(aba_id, self._ids_visiveis(self.user_trab_artes))

    def test_criacao_edicao_e_exclusao_aba(self):
        self.client.force_authenticate(user=self.user_trab_artes)
        self.assertEqual(
            self.client.post('/api/abas/', {'nome': 'Negada', 'acesso_publico': True}, format='json').status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.client.force_authenticate(user=self.user_coord_artes)
        resp = self.client.post(
            '/api/abas/',
            {'nome': 'Escala Teatro', 'acesso_publico': True},
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        aba_id = resp.data['id']

        # Criador edita a própria aba
        self.assertEqual(
            self.client.patch(f'/api/abas/{aba_id}/', {'descricao': 'Atualizada'}, format='json').status_code,
            status.HTTP_200_OK,
        )

        # Outro coordenador NÃO edita/exclui aba alheia
        self.client.force_authenticate(user=self.user_misto)
        self.assertEqual(
            self.client.patch(f'/api/abas/{aba_id}/', {'nome': 'Hack'}, format='json').status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(self.client.delete(f'/api/abas/{aba_id}/').status_code, status.HTTP_403_FORBIDDEN)

        # Diretoria edita e exclui qualquer aba
        self.client.force_authenticate(user=self.user_dir)
        self.assertEqual(
            self.client.patch(f'/api/abas/{aba_id}/', {'descricao': 'Revisada'}, format='json').status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(self.client.delete(f'/api/abas/{aba_id}/').status_code, status.HTTP_204_NO_CONTENT)

    def test_aba_inativa_oculta_para_comuns(self):
        self.client.force_authenticate(user=self.user_dir)
        aba_id = self.client.post(
            '/api/abas/',
            {'nome': 'Rascunho', 'acesso_publico': True, 'ativa': False},
            format='json',
        ).data['id']

        self.assertIn(aba_id, self._ids_visiveis(self.user_dir))
        self.assertNotIn(aba_id, self._ids_visiveis(self.user_trab_artes))

    def test_validacoes_e_slug_unico(self):
        self.client.force_authenticate(user=self.user_dir)

        # Sem nenhuma regra de acesso -> 400
        self.assertEqual(
            self.client.post('/api/abas/', {'nome': 'Sem Regra'}, format='json').status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        # URL inválida -> 400
        self.assertEqual(
            self.client.post(
                '/api/abas/',
                {'nome': 'Link Ruim', 'tipo': 'LINK', 'acesso_publico': True, 'configuracoes': {'url_externa': 'ftp://x.com'}},
                format='json',
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        # Cargo inválido -> 400
        self.assertEqual(
            self.client.post(
                '/api/abas/',
                {'nome': 'Cargo Ruim', 'cargos_permitidos': ['CHEFE']},
                format='json',
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        # Slugs únicos para nomes repetidos
        a1 = self.client.post('/api/abas/', {'nome': 'Escala', 'acesso_publico': True}, format='json').data
        a2 = self.client.post('/api/abas/', {'nome': 'Escala', 'acesso_publico': True}, format='json').data
        self.assertNotEqual(a1['slug'], a2['slug'])
        self.assertEqual(AbaPersonalizada.objects.count(), 2)