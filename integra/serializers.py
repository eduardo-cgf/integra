from rest_framework import serializers
from .models import Setor, Atividade, Integrante, Evento, AbaPersonalizada

CARGOS_VALIDOS_ABA = {'COORDENADOR', 'TRABALHADOR'}


class AbaPersonalizadaSerializer(serializers.ModelSerializer):
    class Meta:
        model = AbaPersonalizada
        fields = [
            'id',
            'nome',
            'slug',
            'descricao',
            'cor',
            'tipo',
            'ordem',
            'ativa',
            'acesso_publico',
            'somente_cargos_permitidos',
            'cargos_permitidos',
            'setores_permitidos',
            'configuracoes',
            'criada_por',
            'criada_em',
        ]
        read_only_fields = ['slug', 'criada_por', 'criada_em']

    def validate_cargos_permitidos(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError('Informe uma lista de cargos.')
        invalidos = [c for c in value if c not in CARGOS_VALIDOS_ABA]
        if invalidos:
            raise serializers.ValidationError(f'Cargo(s) inválido(s): {", ".join(invalidos)}.')
        # Remove duplicados mantendo ordem
        return list(dict.fromkeys(value))

    def validate_configuracoes(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError('As configurações devem ser um objeto JSON.')
        url = (value.get('url_externa') or '').strip()
        if url and not (url.startswith('http://') or url.startswith('https://')):
            raise serializers.ValidationError('A URL externa deve começar com http:// ou https://.')
        return value

    def validate(self, attrs):
        inst = self.instance
        acesso_publico = attrs.get('acesso_publico', getattr(inst, 'acesso_publico', False))
        somente_cargos_permitidos = attrs.get('somente_cargos_permitidos', getattr(inst, 'somente_cargos_permitidos', False))
        cargos = attrs.get('cargos_permitidos', getattr(inst, 'cargos_permitidos', []))

        if 'setores_permitidos' in attrs:
            tem_setores = len(attrs['setores_permitidos']) > 0
        elif inst is not None:
            tem_setores = inst.setores_permitidos.exists()
        else:
            tem_setores = False

        if not acesso_publico and not somente_cargos_permitidos and not cargos and not tem_setores:
            raise serializers.ValidationError(
                'Defina quem pode acessar: marque "Todos os usuários", "Somente Diretoria" ou selecione ao menos um cargo/setor.'
            )
        return attrs

class SetorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Setor
        fields = ['id', 'nome', 'descricao']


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