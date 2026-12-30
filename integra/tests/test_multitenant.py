from datetime import date
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from rest_framework import status
from integra.permissions import (
    is_admin_org,
    pode_gerenciar_abas,
    pode_gerenciar_atividades,
    pode_gerenciar_usuarios,
    tem_acesso_org,
    usuario_pode_acessar_aba,
    usuario_pode_editar_aba,
)
from integra.models import (
    AbaPersonalizada,
    Atividade,
    Cargo,
    ConfigOrganizacao,
    ConfigPlataforma,
    Integrante,
    MembroSetor,
    Organizacao,
    Setor,
)
from .base import BaseIntegraAPITestCase


class MultiTenantIsolamentoTest(BaseIntegraAPITestCase):
    def setUp(self):
        super().setUp()
        self.org_b = self.criar_org_secundaria()
        self.user_super = User.objects.create_superuser('super_mt', 'super@mt.com', 'senha123')
        self.user_admin_a, _ = self.criar_usuario_com_vinculos(
            'admin_a',
            'Admin A',
            [(self.setor_diretoria, self.cargo_trab)],
            org=self.org,
        )
        self.user_admin_b, self.int_admin_b = self.criar_usuario_com_vinculos(
            'admin_b',
            'Admin B',
            [(self.org_b['setor'], self.org_b['cargo_admin'])],
            org=self.org_b['org'],
        )

    def test_seed_migration_0010_meac_e_plataforma(self):
        self.assertTrue(ConfigPlataforma.objects.filter(pk=1).exists())
        meac = Organizacao.objects.filter(slug='meac').first()
        self.assertIsNotNone(meac)
        self.assertTrue(ConfigOrganizacao.objects.filter(organizacao=meac).exists())
        cargos_meac = set(Cargo.objects.filter(organizacao=meac).values_list('nome', flat=True))
        self.assertTrue({'Trabalhador', 'Coordenador'}.issubset(cargos_meac))

    def test_rotas_html_e_organizacao_inexistente_ou_inativa(self):
        self.assertEqual(self.client.get('/').status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get(f'/app/{self.org.slug}/').status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get('/app/nao-existe-xyz/').status_code, status.HTTP_404_NOT_FOUND)

        Organizacao.objects.create(
            slug='org-inativa',
            nome='Org Inativa',
            ativa=False,
            visivel_na_landing=False,
        )
        self.assertEqual(self.client.get('/app/org-inativa/').status_code, status.HTTP_404_NOT_FOUND)

    def test_plataforma_config_e_criacao_orgs_apenas_superuser(self):
        # Admin comum da org-a NÃO altera plataforma nem cria organizações
        self.client.force_authenticate(user=self.user_admin_a)
        self.assertEqual(
            self.client.patch(
                '/api/plataforma/config/',
                {'nome_plataforma': 'Hack'},
                format='json',
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.post(
                '/api/plataforma/organizacoes/',
                {'nome': 'Org Negada', 'preset_inicial': 'EM_BRANCO'},
                format='json',
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Superusuário edita plataforma e cria organizações com presets
        self.client.force_authenticate(user=self.user_super)
        r_cfg = self.client.patch(
            '/api/plataforma/config/',
            {'nome_plataforma': 'Integra Hub', 'cor_primaria': '#123456'},
            format='json',
        )
        self.assertEqual(r_cfg.status_code, status.HTTP_200_OK)
        self.assertEqual(r_cfg.data['nome_plataforma'], 'Integra Hub')

        r_moc = self.client.post(
            '/api/plataforma/organizacoes/',
            {
                'nome': 'Grupo Jovem Luz',
                'slug': 'grupo-luz',
                'preset_inicial': 'MOCIDADE',
                'visivel_na_landing': True,
            },
            format='json',
        )
        self.assertEqual(r_moc.status_code, status.HTTP_201_CREATED)
        org_luz = Organizacao.objects.get(slug='grupo-luz')
        cfg_luz = ConfigOrganizacao.objects.get(organizacao=org_luz)
        self.assertTrue(cfg_luz.modulos_ativos.get('anjo'))
        self.assertTrue(Cargo.objects.filter(organizacao=org_luz).exists())

        r_oculta = self.client.post(
            '/api/plataforma/organizacoes/',
            {
                'nome': 'Projeto Interno',
                'slug': 'interno',
                'preset_inicial': 'EM_BRANCO',
                'visivel_na_landing': False,
            },
            format='json',
        )
        self.assertEqual(r_oculta.status_code, status.HTTP_201_CREATED)
        org_interno = Organizacao.objects.get(slug='interno')
        self.assertTrue(ConfigOrganizacao.objects.filter(organizacao=org_interno).exists())

        # Superusuário vê oculta na vitrine; anônimo não vê
        slugs_super = {o['slug'] for o in self.results(self.client.get('/api/plataforma/organizacoes/').data)}
        self.assertIn('grupo-luz', slugs_super)
        self.assertIn('interno', slugs_super)

        self.client.force_authenticate(user=None)
        slugs_pub = {o['slug'] for o in self.results(self.client.get('/api/plataforma/organizacoes/').data)}
        self.assertIn('grupo-luz', slugs_pub)
        self.assertNotIn('interno', slugs_pub)

    def test_isolamento_leitura_e_escrita_entre_organizacoes(self):
        self.client.force_authenticate(user=self.user_admin_a)

        for rota in (
            '/me/',
            '/config/',
            '/cargos/',
            '/setores/',
            '/atividades/',
            '/integrantes/',
            '/eventos/',
            '/abas/',
            '/usuarios/',
        ):
            resp = self.client.get(self.api_url(rota, org=self.org_b['org']))
            self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN, f'Falha de isolamento em {rota}')

        # Listagens da org-a não vazam registros da org-b
        ids_int_a = {i['id'] for i in self.results(self.client.get(self.api_url('/integrantes/')).data)}
        self.assertNotIn(self.int_admin_b.id, ids_int_a)

        ids_set_a = {s['id'] for s in self.results(self.client.get(self.api_url('/setores/')).data)}
        self.assertNotIn(self.org_b['setor'].id, ids_set_a)

    def test_unicidade_por_organizacao(self):
        # Mesmos nomes/slugs permitidos em organizações diferentes
        Setor.objects.create(organizacao=self.org_b['org'], nome='Artes')
        Cargo.objects.create(organizacao=self.org_b['org'], nome='Trabalhador', slug='trabalhador')
        AbaPersonalizada.objects.create(
            organizacao=self.org,
            nome='Escala',
            slug='escala',
            acesso_publico=True,
        )
        AbaPersonalizada.objects.create(
            organizacao=self.org_b['org'],
            nome='Escala',
            slug='escala',
            acesso_publico=True,
        )

        # Duplicatas dentro da mesma org devem falhar
        with transaction.atomic(), self.assertRaises(IntegrityError):
            Setor.objects.create(organizacao=self.org, nome='Artes')

        with transaction.atomic(), self.assertRaises(IntegrityError):
            Cargo.objects.create(organizacao=self.org, nome='Trabalhador', slug='outro-slug')

        with transaction.atomic(), self.assertRaises(IntegrityError):
            Cargo.objects.create(organizacao=self.org, nome='Outro Nome', slug='trabalhador')

        with transaction.atomic(), self.assertRaises(IntegrityError):
            AbaPersonalizada.objects.create(
                organizacao=self.org,
                nome='Escala Dup',
                slug='escala',
                acesso_publico=True,
            )

        with transaction.atomic(), self.assertRaises(IntegrityError):
            MembroSetor.objects.create(
                integrante=self.integrante,
                setor=self.setor_artes,
                cargo=self.cargo_coord,
            )

        with transaction.atomic(), self.assertRaises(IntegrityError):
            Integrante.objects.create(
                organizacao=self.org,
                nome='Duplicado User',
                usuario=self.user_admin_a,
            )

    def test_bloqueia_contaminacao_cruzada_orm_e_api(self):
        # ORM: MembroSetor com setor ou cargo de outra org
        with transaction.atomic(), self.assertRaises(ValidationError):
            v1 = MembroSetor(
                integrante=self.integrante,
                setor=self.org_b['setor'],
                cargo=self.cargo_trab,
            )
            v1.full_clean()
            v1.save()

        with transaction.atomic(), self.assertRaises(ValidationError):
            v2 = MembroSetor(
                integrante=self.integrante,
                setor=self.setor_artes,
                cargo=self.org_b['cargo_trab'],
            )
            v2.full_clean()
            v2.save()

        # ORM/Signal: AbaPersonalizada com Cargo de outra org (valida signal validar_org_cargo_na_aba)
        aba_a = AbaPersonalizada.objects.create(
            organizacao=self.org,
            nome='Aba Isolada',
            slug='aba-isolada',
            acesso_publico=False,
        )
        with transaction.atomic(), self.assertRaises(ValidationError):
            aba_a.cargos_permitidos.add(self.org_b['cargo_trab'])

        # API: admin da org-a tenta usar IDs da org-b
        self.client.force_authenticate(user=self.user_admin_a)

        self.assertEqual(
            self.client.post(
                self.api_url('/abas/'),
                {'nome': 'Aba Ruim', 'cargos_permitidos': [self.org_b['cargo_trab'].id]},
                format='json',
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(
            self.client.patch(
                self.api_url(f'/integrantes/{self.integrante.id}/'),
                {'atividades': [self.org_b['atividade'].id]},
                format='json',
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(
            self.client.post(
                self.api_url('/eventos/'),
                {'atividade': self.org_b['atividade'].id, 'data': '2026-12-30'},
                format='json',
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        # Atividade aberta na org-a NÃO aceita presente da org-b
        ativ_aberta_a = Atividade.objects.create(organizacao=self.org, nome='Geral Org A')
        self.assertEqual(
            self.client.post(
                self.api_url('/eventos/'),
                {
                    'atividade': ativ_aberta_a.id,
                    'data': str(date(2026, 12, 30)),
                    'presentes': [self.int_admin_b.id],
                },
                format='json',
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_usuario_compartilhado_entre_organizacoes(self):
        int_a_em_b = Integrante.objects.create(
            organizacao=self.org_b['org'],
            nome='Admin A na Org B',
        )

        # Admin comum não pode vincular conta existente (restrito a superusuário)
        self.client.force_authenticate(user=self.user_admin_a)
        self.assertEqual(
            self.client.post(
                self.api_url('/usuarios/vincular_existente/', org=self.org_b['org']),
                {'username': self.user_admin_a.username, 'integrante_id': int_a_em_b.id},
                format='json',
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Superusuário vincula o mesmo User à org-b
        self.client.force_authenticate(user=self.user_super)
        resp_vinc = self.client.post(
            self.api_url('/usuarios/vincular_existente/', org=self.org_b['org']),
            {'username': self.user_admin_a.username, 'integrante_id': int_a_em_b.id},
            format='json',
        )
        self.assertIn(resp_vinc.status_code, (status.HTTP_200_OK, status.HTTP_201_CREATED))

        # Agora user_admin_a acessa as duas organizações
        self.client.force_authenticate(user=self.user_admin_a)
        self.assertEqual(self.client.get(self.api_url('/me/', org=self.org)).status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.client.get(self.api_url('/me/', org=self.org_b['org'])).status_code,
            status.HTTP_200_OK,
        )

        # Desvincular/excluir da org-b NÃO apaga o User nem derruba o acesso à org-a
        self.client.force_authenticate(user=self.user_super)
        resp_del = self.client.delete(
            self.api_url(f'/usuarios/{self.user_admin_a.id}/', org=self.org_b['org'])
        )
        self.assertEqual(resp_del.status_code, status.HTTP_204_NO_CONTENT)
        self.assertTrue(User.objects.filter(pk=self.user_admin_a.id).exists())

        self.client.force_authenticate(user=self.user_admin_a)
        self.assertEqual(self.client.get(self.api_url('/me/', org=self.org)).status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.client.get(self.api_url('/me/', org=self.org_b['org'])).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def _criar_org_inativa_com_admin(self, slug='org-inativa-api'):
        org = Organizacao.objects.create(
            slug=slug,
            nome='Org Inativa API',
            ativa=True,  # nasce ativa só para validarmos o antes/depois nos helpers
            visivel_na_landing=False,
        )
        cargo = Cargo.objects.create(
            organizacao=org,
            nome='Gestor',
            slug='gestor',
            is_admin_geral=True,
            pode_gerenciar_atividades=True,
            pode_gerenciar_abas=True,
            pode_gerenciar_usuarios=True,
        )
        setor = Setor.objects.create(
            organizacao=org,
            nome='Diretoria',
            is_diretoria=True,
        )
        user, integrante = self.criar_usuario_com_vinculos(
            f'admin_{slug}',
            'Admin Inativa',
            [(setor, cargo)],
            org=org,
        )
        aba = AbaPersonalizada.objects.create(
            organizacao=org,
            nome='Avisos',
            slug='avisos',
            acesso_publico=True,
            criada_por=user,
        )
        return org, user, integrante, aba

    def test_organizacao_inativa_bloqueia_html_e_api_para_anonimo_e_membro(self):
        org_inativa, user_membro, _, _ = self._criar_org_inativa_com_admin()
        org_inativa.ativa = False
        org_inativa.save(update_fields=['ativa'])

        # 1. Visitante anônimo
        self.client.force_authenticate(user=None)
        self.client.logout()
        self.assertEqual(self.client.get(f'/app/{org_inativa.slug}/').status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(
            self.client.get(self.api_url('/config/publica/', org=org_inativa)).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        for rota in ('/me/', '/config/', '/setores/', '/integrantes/'):
            self.assertEqual(
                self.client.get(self.api_url(rota, org=org_inativa)).status_code,
                status.HTTP_404_NOT_FOUND,
            )

        # 2. Membro legítimo (e admin) da própria organização inativa
        self.client.force_authenticate(user=user_membro)
        for rota in ('/me/', '/config/', '/cargos/', '/setores/', '/atividades/', '/integrantes/', '/eventos/', '/abas/', '/usuarios/'):
            self.assertEqual(
                self.client.get(self.api_url(rota, org=org_inativa)).status_code,
                status.HTTP_404_NOT_FOUND,
                f'Rota {rota} não bloqueou organização inativa',
            )

    def test_organizacao_inativa_com_token_invalido(self):
        org_inativa, _, _, _ = self._criar_org_inativa_com_admin('org-inativa-jwt')
        org_inativa.ativa = False
        org_inativa.save(update_fields=['ativa'])

        self.client.force_authenticate(user=None)
        self.client.credentials(HTTP_AUTHORIZATION='Bearer token-invalido-xyz')
        try:
            resp = self.client.get(self.api_url('/setores/', org=org_inativa))
        finally:
            self.client.credentials()

        # espera 404 (checa ativa=True antes de autenticar)
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)

    def test_organizacao_inativa_acesso_superusuario(self):
        org_inativa, _, _, _ = self._criar_org_inativa_com_admin('org-inativa-super')
        org_inativa.ativa = False
        org_inativa.save(update_fields=['ativa'])

        self.client.force_authenticate(user=self.user_super)
        self.client.force_login(self.user_super)
        try:
            # Opção A: tudo da rota da org retorna 404 também para superusuário
            self.assertEqual(self.client.get(f'/app/{org_inativa.slug}/').status_code, status.HTTP_404_NOT_FOUND)
            self.assertEqual(
                self.client.get(self.api_url('/config/publica/', org=org_inativa)).status_code,
                status.HTTP_404_NOT_FOUND,
            )
            self.assertEqual(
                self.client.get(self.api_url('/me/', org=org_inativa)).status_code,
                status.HTTP_404_NOT_FOUND,
            )
            self.assertEqual(
                self.client.get(self.api_url('/setores/', org=org_inativa)).status_code,
                status.HTTP_404_NOT_FOUND,
            )

            # Gestão pela plataforma continua disponível para o superusuário
            self.assertEqual(
                self.client.get(f'/api/plataforma/organizacoes/{org_inativa.slug}/').status_code,
                status.HTTP_200_OK,
            )
        finally:
            self.client.logout()

    def test_helpers_permissao_negam_organizacao_inativa(self):
        org_inativa, user_admin_inativa, _, aba = self._criar_org_inativa_com_admin('org-inativa-perm')

        # Ativa: confirma que todas as permissões eram True antes de desativar
        self.assertTrue(tem_acesso_org(user_admin_inativa, org_inativa))
        self.assertTrue(is_admin_org(user_admin_inativa, org_inativa))
        self.assertTrue(pode_gerenciar_atividades(user_admin_inativa, org_inativa))
        self.assertTrue(pode_gerenciar_abas(user_admin_inativa, org_inativa))
        self.assertTrue(pode_gerenciar_usuarios(user_admin_inativa, org_inativa))
        self.assertTrue(usuario_pode_acessar_aba(user_admin_inativa, org_inativa, aba))
        self.assertTrue(usuario_pode_editar_aba(user_admin_inativa, org_inativa, aba))

        # Inativa: todos os helpers passam a negar
        org_inativa.ativa = False
        org_inativa.save(update_fields=['ativa'])

        self.assertFalse(tem_acesso_org(user_admin_inativa, org_inativa))
        self.assertFalse(is_admin_org(user_admin_inativa, org_inativa))
        self.assertFalse(pode_gerenciar_atividades(user_admin_inativa, org_inativa))
        self.assertFalse(pode_gerenciar_abas(user_admin_inativa, org_inativa))
        self.assertFalse(pode_gerenciar_usuarios(user_admin_inativa, org_inativa))
        self.assertFalse(usuario_pode_acessar_aba(user_admin_inativa, org_inativa, aba))
        self.assertFalse(usuario_pode_editar_aba(user_admin_inativa, org_inativa, aba))

        # Opção A: nega também para superusuário (troque por assertTrue na Opção B)
        self.assertFalse(tem_acesso_org(self.user_super, org_inativa))
        self.assertFalse(is_admin_org(self.user_super, org_inativa))