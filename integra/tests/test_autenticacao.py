from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from integra.models import ConfigOrganizacao, ConfigPlataforma, Integrante, Organizacao


class AutenticacaoAPITest(APITestCase):
    def setUp(self):
        ConfigPlataforma.objects.get_or_create(pk=1)
        self.org, _ = Organizacao.objects.get_or_create(
            slug='org-auth',
            defaults={'nome': 'Org Auth', 'ativa': True, 'visivel_na_landing': True},
        )
        ConfigOrganizacao.objects.get_or_create(
            organizacao=self.org,
            defaults={'nome_sistema': 'Integra', 'subtitulo': 'Auth'},
        )
        self.user = User.objects.create_user(username='admin_test', password='senha123')
        Integrante.objects.create(
            organizacao=self.org,
            nome='Admin Test',
            usuario=self.user,
        )
        self.user_sem_org = User.objects.create_user(username='estranho', password='senha123')

    def test_acesso_negado_sem_token(self):
        self.assertEqual(
            self.client.get(f'/api/org/{self.org.slug}/setores/').status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.get(f'/api/org/{self.org.slug}/me/').status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_usuario_sem_vinculo_na_org_recebe_403(self):
        self.client.force_authenticate(user=self.user_sem_org)
        self.assertEqual(
            self.client.get(f'/api/org/{self.org.slug}/setores/').status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.get(f'/api/org/{self.org.slug}/me/').status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_obter_token_e_acessar_endpoint(self):
        token_resp = self.client.post(
            reverse('token_obtain_pair'),
            {'username': 'admin_test', 'password': 'senha123'},
            format='json',
        )
        self.assertEqual(token_resp.status_code, status.HTTP_200_OK)
        access_token = token_resp.data['access']

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        self.assertEqual(
            self.client.get(f'/api/org/{self.org.slug}/setores/').status_code,
            status.HTTP_200_OK,
        )

        me_resp = self.client.get(f'/api/org/{self.org.slug}/me/')
        self.assertEqual(me_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(me_resp.data['username'], 'admin_test')

    def test_endpoints_publicos_funcionam_sem_token(self):
        self.assertEqual(
            self.client.get('/api/plataforma/config/').status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            self.client.get('/api/plataforma/organizacoes/').status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            self.client.get(f'/api/org/{self.org.slug}/config/publica/').status_code,
            status.HTTP_200_OK,
        )