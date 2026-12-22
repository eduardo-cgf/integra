from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase


class AutenticacaoAPITest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='admin_test', password='senha123')

    def test_acesso_negado_sem_token(self):
        response = self.client.get('/api/setores/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_obter_token_e_acessar_endpoint(self):
        token_resp = self.client.post(
            reverse('token_obtain_pair'),
            {'username': 'admin_test', 'password': 'senha123'},
            format='json',
        )
        self.assertEqual(token_resp.status_code, status.HTTP_200_OK)
        access_token = token_resp.data['access']

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        response = self.client.get('/api/setores/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)