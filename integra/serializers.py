from rest_framework import serializers
from .models import Setor, Atividade, Integrante, Evento


class SetorSerializer(serializers.ModelSerializer):
    nome_display = serializers.CharField(source='get_nome_display', read_only=True)

    class Meta:
        model = Setor
        fields = ['id', 'nome', 'nome_display', 'descricao']


class AtividadeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Atividade
        fields = '__all__'


class IntegranteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Integrante
        fields = '__all__'

    def validate(self, data):
        # Valida apenas se o campo 'atividades' estiver sendo enviado na requisição
        if 'atividades' in data:
            if 'setores' in data:
                setores_integrante = {s.id for s in data['setores']}
            elif self.instance:
                setores_integrante = set(self.instance.setores.values_list('id', flat=True))
            else:
                setores_integrante = set()

            atividades_invalidas = []
            for atividade in data['atividades']:
                setores_atividade = set(atividade.setores.values_list('id', flat=True))
                if not setores_integrante.intersection(setores_atividade):
                    atividades_invalidas.append(atividade.nome)

            if atividades_invalidas:
                raise serializers.ValidationError({
                    'atividades': (
                        f'O integrante não pertence a nenhum setor permitido para: '
                        f'{", ".join(atividades_invalidas)}.'
                    )
                })

        return data


class EventoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Evento
        fields = '__all__'

    def validate(self, data):
        if 'presentes' in data:
            atividade = data.get('atividade') or (self.instance.atividade if self.instance else None)
            if atividade:
                setores_atividade = set(atividade.setores.values_list('id', flat=True))
                if setores_atividade:
                    invalidos = []

                    for integrante in data['presentes']:
                        setores_integrante = set(integrante.setores.values_list('id', flat=True))
                        if not setores_integrante.intersection(setores_atividade):
                            invalidos.append(integrante.nome)

                    if invalidos:
                        raise serializers.ValidationError({
                            'presentes': (
                                f'Os seguintes integrantes não pertencem a nenhum setor da atividade '
                                f'"{atividade.nome}": {", ".join(invalidos)}.'
                            )
                        })

        return data