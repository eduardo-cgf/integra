from datetime import date
from django.contrib.auth.models import User
from rest_framework.test import APITestCase

from integra.models import (
    Atividade,
    Cargo,
    ConfigOrganizacao,
    ConfigPlataforma,
    Integrante,
    MembroSetor,
    Organizacao,
    Setor,
)


class BaseIntegraAPITestCase(APITestCase):
    def setUp(self):
        ConfigPlataforma.objects.get_or_create(pk=1)

        self.org, _ = Organizacao.objects.get_or_create(
            slug='org-a',
            defaults={
                'nome': 'Organização A',
                'preset_inicial': 'MOCIDADE',
                'ativa': True,
                'visivel_na_landing': True,
            },
        )
        ConfigOrganizacao.objects.get_or_create(
            organizacao=self.org,
            defaults={
                'nome_sistema': 'Integra',
                'subtitulo': 'Org A',
                'modulos_ativos': {
                    'anjo': True,
                    'aniversariantes': True,
                    'chamada': True,
                    'abas_personalizadas': True,
                },
            },
        )

        self.cargo_trab, _ = Cargo.objects.get_or_create(
            organizacao=self.org,
            nome='Trabalhador',
            defaults={
                'slug': 'trabalhador',
                'ordem': 1,
            },
        )
        self.cargo_coord, _ = Cargo.objects.get_or_create(
            organizacao=self.org,
            nome='Coordenador',
            defaults={
                'slug': 'coordenador',
                'ordem': 2,
                'pode_gerenciar_atividades': True,
                'pode_gerenciar_abas': True,
            },
        )

        # Usuário padrão dos testes precisa de vínculo na org-a (senão recebe 403)
        self.user = User.objects.create_user(username='tester', password='senha123')
        self.integrante_tester = Integrante.objects.create(
            organizacao=self.org,
            nome='Tester',
            data_aniversario=date(2000, 1, 1),
            usuario=self.user,
        )
        self.client.force_authenticate(user=self.user)

        self.setor_artes, _ = Setor.objects.get_or_create(
            organizacao=self.org,
            nome='Artes',
        )
        self.setor_esporte, _ = Setor.objects.get_or_create(
            organizacao=self.org,
            nome='Esporte e Lazer',
        )
        self.setor_diretoria, _ = Setor.objects.get_or_create(
            organizacao=self.org,
            nome='Diretoria',
            defaults={'is_diretoria': True},
        )
        if not self.setor_diretoria.is_diretoria:
            self.setor_diretoria.is_diretoria = True
            self.setor_diretoria.save(update_fields=['is_diretoria'])

        self.ativ_artes = Atividade.objects.create(
            organizacao=self.org,
            nome='Ensaio de Teatro',
        )
        self.ativ_artes.setores.add(self.setor_artes)

        self.ativ_esporte = Atividade.objects.create(
            organizacao=self.org,
            nome='Gincana da Mocidade',
        )
        self.ativ_esporte.setores.add(self.setor_esporte)

        self.ativ_mista = Atividade.objects.create(
            organizacao=self.org,
            nome='Encontro Cultural e Esportivo',
        )
        self.ativ_mista.setores.add(self.setor_artes, self.setor_esporte)

        self.integrante = Integrante.objects.create(
            organizacao=self.org,
            nome='Ana Silva',
            data_aniversario=date(2000, 5, 15),
            email='ana@integra.com',
            celular='62999990000',
        )
        MembroSetor.objects.create(
            integrante=self.integrante,
            setor=self.setor_artes,
            cargo=self.cargo_trab,
        )

    def api_url(self, path, org=None):
        alvo = org or self.org
        clean = path if path.startswith('/') else f'/{path}'
        return f'/api/org/{alvo.slug}{clean}'

    def results(self, data):
        if isinstance(data, dict) and 'results' in data:
            return data['results']
        return data

    def criar_usuario_com_vinculos(
        self,
        username,
        nome,
        vinculos,
        org=None,
        email=None,
        password='senha123',
        data_aniversario=date(2001, 1, 1),
    ):
        """Cria User + Integrante na organização com lista de tuplas (setor, cargo)."""
        alvo = org or self.org
        user = User.objects.create_user(
            username=username,
            email=email or f'{username}@integra.com',
            password=password,
        )
        integrante = Integrante.objects.create(
            organizacao=alvo,
            nome=nome,
            data_aniversario=data_aniversario,
            email=email,
            usuario=user,
        )
        for setor, cargo in vinculos:
            MembroSetor.objects.create(
                integrante=integrante,
                setor=setor,
                cargo=cargo,
            )
        return user, integrante

    def criar_org_secundaria(self, slug='org-b', nome='Organização B'):
        org_b, _ = Organizacao.objects.get_or_create(
            slug=slug,
            defaults={
                'nome': nome,
                'preset_inicial': 'EM_BRANCO',
                'ativa': True,
                'visivel_na_landing': True,
            },
        )
        ConfigOrganizacao.objects.get_or_create(
            organizacao=org_b,
            defaults={
                'nome_sistema': 'Integra',
                'subtitulo': nome,
                'modulos_ativos': {
                    'anjo': False,
                    'aniversariantes': True,
                    'chamada': True,
                    'abas_personalizadas': True,
                },
            },
        )
        cargo_trab_b, _ = Cargo.objects.get_or_create(
            organizacao=org_b,
            nome='Membro',
            defaults={'slug': 'membro', 'ordem': 1},
        )
        cargo_admin_b, _ = Cargo.objects.get_or_create(
            organizacao=org_b,
            nome='Gestor',
            defaults={
                'slug': 'gestor',
                'ordem': 2,
                'is_admin_geral': True,
                'pode_gerenciar_atividades': True,
                'pode_gerenciar_abas': True,
                'pode_gerenciar_usuarios': True,
            },
        )
        setor_b, _ = Setor.objects.get_or_create(
            organizacao=org_b,
            nome='Equipe Principal',
        )
        ativ_b = Atividade.objects.create(organizacao=org_b, nome='Reunião B')
        ativ_b.setores.add(setor_b)
        return {
            'org': org_b,
            'cargo_trab': cargo_trab_b,
            'cargo_admin': cargo_admin_b,
            'setor': setor_b,
            'atividade': ativ_b,
        }