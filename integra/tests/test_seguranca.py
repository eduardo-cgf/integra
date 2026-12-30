from django.contrib.auth.models import User
from rest_framework.test import APITestCase

from integra.models import Cargo, Integrante, MembroSetor, Organizacao, Setor


class SegurancaAdminTests(APITestCase):
    def setUp(self):
        org = Organizacao.objects.create(nome='Org')
        setor = Setor.objects.create(organizacao=org, nome='Setor')

        def pessoa(nome, com_login=True, **flags):
            cargo = Cargo.objects.create(organizacao=org, nome=nome, **flags)
            user = User.objects.create_user(nome, password='senha123') if com_login else None
            integrante = Integrante.objects.create(organizacao=org, nome=nome, usuario=user)
            MembroSetor.objects.create(integrante=integrante, setor=setor, cargo=cargo)
            return user, integrante

        self.membro, _ = pessoa('membro')
        self.gerente, _ = pessoa('gerente', pode_gerenciar_usuarios=True)
        self.admin, self.int_admin = pessoa('admin', is_admin_geral=True)
        _, self.admin_sem_login = pessoa('livre', com_login=False, is_admin_geral=True)
        self.base = f'/api/org/{org.slug}'

    def test_membro_nao_exclui_integrante(self):
        self.client.force_authenticate(self.membro)
        resp = self.client.delete(f'{self.base}/integrantes/{self.int_admin.id}/')
        self.assertEqual(resp.status_code, 403)

    def test_gerente_nao_altera_nem_remove_admin(self):
        self.client.force_authenticate(self.gerente)
        url = f'{self.base}/usuarios/{self.admin.id}/'
        resp = self.client.patch(url, {'password': 'invadido1'}, format='json')
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(self.client.delete(url).status_code, 403)

    def test_gerente_nao_vira_admin(self):
        self.client.force_authenticate(self.gerente)
        resp = self.client.patch(
            f'{self.base}/usuarios/{self.gerente.id}/',
            {'integrante_id': self.admin_sem_login.id},
            format='json',
        )
        self.assertEqual(resp.status_code, 403)