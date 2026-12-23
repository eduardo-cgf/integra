from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase


class AutenticacaoAPITest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='admin_test', password='senha123')

    def test_acesso_negado_sem_token(self):
        self.assertEqual(self.client.get('/api/setores/').status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.client.get('/api/me/').status_code, status.HTTP_401_UNAUTHORIZED)

    def test_obter_token_e_acessar_endpoint(self):
        token_resp = self.client.post(
            reverse('token_obtain_pair'),
            {'username': 'admin_test', 'password': 'senha123'},
            format='json',
        )
        self.assertEqual(token_resp.status_code, status.HTTP_200_OK)
        access_token = token_resp.data['access']

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        self.assertEqual(self.client.get('/api/setores/').status_code, status.HTTP_200_OK)

        me_resp = self.client.get('/api/me/')
        self.assertEqual(me_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(me_resp.data['username'], 'admin_test')