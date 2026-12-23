from django.contrib.auth.models import User
from django.db import transaction
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied

from .models import (
    AbaPersonalizada,
    Atividade,
    CargoSetor,
    Evento,
    Integrante,
    MembroSetor,
    Setor,
)
from .permissions import is_diretoria, usuario_pode_editar_aba

_NAO_ENVIADO = object()
CARGOS_VALIDOS_ABA = {'COORDENADOR', 'TRABALHADOR'}


class AbaPersonalizadaSerializer(serializers.ModelSerializer):
    pode_editar = serializers.SerializerMethodField()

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
            'pode_editar',
        ]
        read_only_fields = ['slug', 'criada_por', 'criada_em']

    def get_pode_editar(self, obj):
        request = self.context.get('request')
        return bool(request and usuario_pode_editar_aba(request.user, obj))

    def validate_cargos_permitidos(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError('Informe uma lista de cargos.')
        invalidos = [c for c in value if c not in CARGOS_VALIDOS_ABA]
        if invalidos:
            raise serializers.ValidationError(f'Cargo(s) inválido(s): {", ".join(invalidos)}.')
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
        somente_dir = attrs.get(
            'somente_cargos_permitidos',
            getattr(inst, 'somente_cargos_permitidos', False),
        )
        cargos = attrs.get('cargos_permitidos', getattr(inst, 'cargos_permitidos', []))

        request = self.context.get('request')
        if attrs.get('somente_cargos_permitidos') and request and not is_diretoria(request.user):
            raise PermissionDenied('Apenas a Diretoria pode criar ou marcar uma aba como "Somente Diretoria".')

        if 'setores_permitidos' in attrs:
            tem_setores = len(attrs['setores_permitidos']) > 0
        elif inst is not None:
            tem_setores = inst.setores_permitidos.exists()
        else:
            tem_setores = False

        if not acesso_publico and not somente_dir and not cargos and not tem_setores:
            raise serializers.ValidationError(
                'Defina quem pode acessar: marque "Todos os usuários", "Somente Diretoria" ou selecione ao menos um cargo/setor.'
            )
        return attrs


class MembroSetorSerializer(serializers.ModelSerializer):
    setor_nome = serializers.CharField(source='setor.nome', read_only=True)
    cargo_display = serializers.CharField(source='get_cargo_display', read_only=True)

    class Meta:
        model = MembroSetor
        fields = ['id', 'setor', 'setor_nome', 'cargo', 'cargo_display']


class MembroSetorWriteSerializer(serializers.Serializer):
    setor = serializers.PrimaryKeyRelatedField(queryset=Setor.objects.all())
    cargo = serializers.ChoiceField(choices=CargoSetor.choices, default=CargoSetor.TRABALHADOR)


class SetorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Setor
        fields = ['id', 'nome', 'descricao', 'is_diretoria']


class AtividadeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Atividade
        fields = '__all__'


class IntegranteSerializer(serializers.ModelSerializer):
    vinculos_setor = MembroSetorSerializer(many=True, read_only=True)
    vinculos = MembroSetorWriteSerializer(many=True, write_only=True, required=False)
    usuario_username = serializers.CharField(source='usuario.username', read_only=True, default=None)

    class Meta:
        model = Integrante
        fields = (
            'id',
            'nome',
            'data_aniversario',
            'email',
            'celular',
            'anjo',
            'setores',
            'atividades',
            'vinculos_setor',
            'vinculos',
            'usuario',
            'usuario_username',
        )
        read_only_fields = ('usuario', 'setores')

    def validate_vinculos(self, value):
        vistos = set()
        for item in value:
            sid = item['setor'].id
            if sid in vistos:
                raise serializers.ValidationError('Não repita o mesmo setor para o mesmo integrante.')
            vistos.add(sid)
        return value

    def validate(self, data):
        if 'vinculos' in data:
            request = self.context.get('request')
            novos = {(v['setor'].id, v['cargo']) for v in data['vinculos']}
            atuais = (
                set(self.instance.vinculos_setor.values_list('setor_id', 'cargo'))
                if self.instance else set()
            )
            if novos != atuais and request and not is_diretoria(request.user):
                raise PermissionDenied('Apenas a Diretoria pode alterar setores ou cargos de integrantes.')

        if 'atividades' in data:
            if 'vinculos' in data:
                setores_integrante = {v['setor'].id for v in data['vinculos']}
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

    def _sincronizar_vinculos(self, integrante, vinculos):
        desejados = {v['setor'].id: v['cargo'] for v in vinculos}
        # 1. Cria/atualiza primeiro (preserva atividades mistas ao trocar de setor)
        for setor_id, cargo in desejados.items():
            MembroSetor.objects.update_or_create(
                integrante=integrante,
                setor_id=setor_id,
                defaults={'cargo': cargo},
            )
        # 2. Remove os que saíram (dispara post_delete -> limpa atividades incompatíveis)
        MembroSetor.objects.filter(integrante=integrante).exclude(setor_id__in=desejados.keys()).delete()

    def create(self, validated_data):
        vinculos = validated_data.pop('vinculos', None)
        atividades = validated_data.pop('atividades', None)
        with transaction.atomic():
            integrante = Integrante.objects.create(**validated_data)
            if vinculos is not None:
                self._sincronizar_vinculos(integrante, vinculos)
            if atividades is not None:
                integrante.atividades.set(atividades)
        return integrante

    def update(self, instance, validated_data):
        vinculos = validated_data.pop('vinculos', None)
        atividades = validated_data.pop('atividades', None)
        with transaction.atomic():
            for attr, value in validated_data.items():
                setattr(instance, attr, value)
            instance.save()
            if vinculos is not None:
                self._sincronizar_vinculos(instance, vinculos)
            if atividades is not None:
                instance.atividades.set(atividades)
        return instance


class UsuarioSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, min_length=6)
    integrante_id = serializers.PrimaryKeyRelatedField(
        queryset=Integrante.objects.all(),
        source='integrante_obj',
        required=False,
        allow_null=True,
    )
    integrante_nome = serializers.CharField(source='integrante.nome', read_only=True, default=None)

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'is_active',
            'is_superuser',
            'password',
            'integrante_id',
            'integrante_nome',
        ]
        read_only_fields = ['id', 'is_superuser', 'integrante_nome']

    def validate_integrante_id(self, integrante):
        if integrante is None:
            return None
        if integrante.usuario_id and (self.instance is None or integrante.usuario_id != self.instance.id):
            raise serializers.ValidationError('Este integrante já está vinculado a outro usuário.')
        return integrante

    def create(self, validated_data):
        password = validated_data.pop('password', None)
        integrante = validated_data.pop('integrante_obj', None)
        if not password:
            raise serializers.ValidationError({'password': 'Informe uma senha (mínimo 6 caracteres).'})

        user = User.objects.create_user(password=password, **validated_data)
        if integrante:
            integrante.usuario = user
            integrante.save(update_fields=['usuario'])
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        integrante = validated_data.pop('integrante_obj', _NAO_ENVIADO)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()

        if integrante is not _NAO_ENVIADO:
            Integrante.objects.filter(usuario=instance).update(usuario=None)
            if integrante is not None:
                integrante.usuario = instance
                integrante.save(update_fields=['usuario'])
        return instance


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