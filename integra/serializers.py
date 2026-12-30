import re
from django.contrib.auth.models import User
from django.db import transaction
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied

from .models import (
    AbaPersonalizada,
    Atividade,
    Cargo,
    ConfigOrganizacao,
    ConfigPlataforma,
    Evento,
    Integrante,
    MembroSetor,
    Organizacao,
    Setor,
)
from .permissions import (
    is_admin_org, 
    usuario_pode_editar_aba,
    integrante_e_admin,
)

_NAO_ENVIADO = object()
HEX_RE = re.compile(r'^#[0-9A-Fa-f]{6}$')


def _build_media_url(field, context):
    if not field:
        return None
    request = context.get('request')
    return request.build_absolute_uri(field.url) if request else field.url


class ConfigPlataformaSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConfigPlataforma
        fields = [
            'id',
            'nome_plataforma',
            'subtitulo',
            'descricao',
            'logo',
            'simbolo',
            'cor_primaria',
            'cor_secundaria',
            'cor_destaque',
        ]
        read_only_fields = ['id']


class OrganizacaoPublicaSerializer(serializers.ModelSerializer):
    nome_sistema = serializers.SerializerMethodField()
    subtitulo = serializers.SerializerMethodField()
    tagline = serializers.SerializerMethodField()
    logo = serializers.SerializerMethodField()
    simbolo = serializers.SerializerMethodField()
    cor_primaria = serializers.SerializerMethodField()
    cor_secundaria = serializers.SerializerMethodField()
    cor_destaque = serializers.SerializerMethodField()

    class Meta:
        model = Organizacao
        fields = [
            'id',
            'nome',
            'slug',
            'ordem_landing',
            'nome_sistema',
            'subtitulo',
            'tagline',
            'logo',
            'simbolo',
            'cor_primaria',
            'cor_secundaria',
            'cor_destaque',
        ]

    def _cfg(self, obj):
        return getattr(obj, 'config', None)

    def get_nome_sistema(self, obj):
        cfg = self._cfg(obj)
        return cfg.nome_sistema if cfg else 'Integra'

    def get_subtitulo(self, obj):
        cfg = self._cfg(obj)
        return cfg.subtitulo if cfg else ''

    def get_tagline(self, obj):
        cfg = self._cfg(obj)
        return cfg.tagline if cfg else ''

    def get_logo(self, obj):
        cfg = self._cfg(obj)
        return _build_media_url(cfg.logo, self.context) if cfg else None

    def get_simbolo(self, obj):
        cfg = self._cfg(obj)
        return _build_media_url(cfg.simbolo, self.context) if cfg else None

    def get_cor_primaria(self, obj):
        cfg = self._cfg(obj)
        return cfg.cor_primaria if cfg else '#0077b6'

    def get_cor_secundaria(self, obj):
        cfg = self._cfg(obj)
        return cfg.cor_secundaria if cfg else '#6b5ba6'

    def get_cor_destaque(self, obj):
        cfg = self._cfg(obj)
        return cfg.cor_destaque if cfg else '#f27d0c'


class OrganizacaoAdminSerializer(OrganizacaoPublicaSerializer):
    class Meta(OrganizacaoPublicaSerializer.Meta):
        fields = OrganizacaoPublicaSerializer.Meta.fields + [
            'ativa',
            'visivel_na_landing',
            'preset_inicial',
            'criada_em',
        ]
        read_only_fields = ['criada_em']


class ConfigOrganizacaoSerializer(serializers.ModelSerializer):
    organizacao_id = serializers.IntegerField(source='organizacao.id', read_only=True)
    organizacao_nome = serializers.CharField(source='organizacao.nome', required=False)
    organizacao_slug = serializers.CharField(source='organizacao.slug', read_only=True)
    visivel_na_landing = serializers.BooleanField(source='organizacao.visivel_na_landing', required=False)

    class Meta:
        model = ConfigOrganizacao
        fields = [
            'organizacao_id',
            'organizacao_nome',
            'organizacao_slug',
            'visivel_na_landing',
            'nome_sistema',
            'subtitulo',
            'tagline',
            'descricao_inicio',
            'logo',
            'simbolo',
            'cor_primaria',
            'cor_secundaria',
            'cor_destaque',
            'paleta_cores',
            'rotulos',
            'modulos_ativos',
            'campos_extras_schema',
        ]

    def validate_paleta_cores(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError('A paleta deve ser uma lista de cores.')
        for item in value:
            if not isinstance(item, dict) or not HEX_RE.match(str(item.get('hex', ''))):
                raise serializers.ValidationError('Cada cor precisa ter "hex" válido (ex.: #0077b6).')
        return value

    def validate_rotulos(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError('Rótulos deve ser um objeto JSON.')
        return value

    def validate_modulos_ativos(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError('Módulos ativos deve ser um objeto JSON.')
        return value

    def validate_campos_extras_schema(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError('O schema de campos extras deve ser uma lista.')
        return value

    def update(self, instance, validated_data):
        org_data = validated_data.pop('organizacao', {})
        if org_data:
            org = instance.organizacao
            campos = []
            if 'nome' in org_data:
                org.nome = org_data['nome']
                campos.append('nome')
            if 'visivel_na_landing' in org_data:
                org.visivel_na_landing = org_data['visivel_na_landing']
                campos.append('visivel_na_landing')
            if campos:
                org.save(update_fields=campos)
        return super().update(instance, validated_data)


class CargoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cargo
        fields = [
            'id',
            'nome',
            'slug',
            'descricao',
            'is_admin_geral',
            'pode_gerenciar_atividades',
            'pode_gerenciar_abas',
            'pode_gerenciar_usuarios',
            'ordem',
        ]
        read_only_fields = ['id', 'slug']

    def validate_nome(self, value):
        org = self.context['organizacao']
        qs = Cargo.objects.filter(organizacao=org, nome__iexact=value.strip())
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('Já existe um cargo com esse nome nesta organização.')
        return value.strip()


class SetorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Setor
        fields = ['id', 'nome', 'descricao', 'is_diretoria']

    def validate_nome(self, value):
        org = self.context['organizacao']
        qs = Setor.objects.filter(organizacao=org, nome__iexact=value.strip())
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('Já existe um setor com esse nome nesta organização.')
        return value.strip()


class AtividadeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Atividade
        fields = ['id', 'nome', 'descricao', 'setores', 'dados_extras']

    def validate_setores(self, setores):
        org = self.context['organizacao']
        if any(s.organizacao_id != org.id for s in setores):
            raise serializers.ValidationError('Todos os setores devem pertencer a esta organização.')
        return setores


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
            'somente_admin',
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
        org = self.context.get('organizacao')
        return bool(request and org and usuario_pode_editar_aba(request.user, org, obj))

    def validate_cargos_permitidos(self, cargos):
        org = self.context['organizacao']
        if any(c.organizacao_id != org.id for c in cargos):
            raise serializers.ValidationError('Todos os cargos devem pertencer a esta organização.')
        return cargos

    def validate_setores_permitidos(self, setores):
        org = self.context['organizacao']
        if any(s.organizacao_id != org.id for s in setores):
            raise serializers.ValidationError('Todos os setores devem pertencer a esta organização.')
        return setores

    def validate_configuracoes(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError('As configurações devem ser um objeto JSON.')
        url = (value.get('url_externa') or '').strip()
        if url and not (url.startswith('http://') or url.startswith('https://')):
            raise serializers.ValidationError('A URL externa deve começar com http:// ou https://.')
        return value

    def validate(self, attrs):
        inst = self.instance
        org = self.context['organizacao']
        request = self.context.get('request')

        acesso_publico = attrs.get('acesso_publico', getattr(inst, 'acesso_publico', False))
        somente_admin = attrs.get('somente_admin', getattr(inst, 'somente_admin', False))

        if attrs.get('somente_admin') and request and not is_admin_org(request.user, org):
            raise PermissionDenied('Apenas a administração pode marcar uma aba como restrita à administração.')

        if 'cargos_permitidos' in attrs:
            tem_cargos = len(attrs['cargos_permitidos']) > 0
        elif inst is not None:
            tem_cargos = inst.cargos_permitidos.exists()
        else:
            tem_cargos = False

        if 'setores_permitidos' in attrs:
            tem_setores = len(attrs['setores_permitidos']) > 0
        elif inst is not None:
            tem_setores = inst.setores_permitidos.exists()
        else:
            tem_setores = False

        if not acesso_publico and not somente_admin and not tem_cargos and not tem_setores:
            raise serializers.ValidationError(
                'Defina quem pode acessar: marque "Todos os usuários", "Somente Administração" ou selecione ao menos um cargo/setor.'
            )
        return attrs


class MembroSetorSerializer(serializers.ModelSerializer):
    setor_nome = serializers.CharField(source='setor.nome', read_only=True)
    cargo_nome = serializers.CharField(source='cargo.nome', read_only=True)

    class Meta:
        model = MembroSetor
        fields = ['id', 'setor', 'setor_nome', 'cargo', 'cargo_nome']


class MembroSetorWriteSerializer(serializers.Serializer):
    setor = serializers.PrimaryKeyRelatedField(queryset=Setor.objects.all())
    cargo = serializers.PrimaryKeyRelatedField(queryset=Cargo.objects.all())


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
            'dados_extras',
        )
        read_only_fields = ('usuario', 'setores')

    def validate_anjo(self, anjo):
        if anjo and anjo.organizacao_id != self.context['organizacao'].id:
            raise serializers.ValidationError('O anjo/mentor deve pertencer a esta organização.')
        return anjo

    def validate_vinculos(self, value):
        org = self.context['organizacao']
        vistos = set()
        for item in value:
            setor, cargo = item['setor'], item['cargo']
            if setor.organizacao_id != org.id:
                raise serializers.ValidationError(f'O setor "{setor.nome}" não pertence a esta organização.')
            if cargo.organizacao_id != org.id:
                raise serializers.ValidationError(f'O cargo "{cargo.nome}" não pertence a esta organização.')
            if setor.id in vistos:
                raise serializers.ValidationError('Não repita o mesmo setor para o mesmo integrante.')
            vistos.add(setor.id)
        return value

    def validate(self, data):
        org = self.context['organizacao']
        request = self.context.get('request')

        if 'vinculos' in data:
            novos = {(v['setor'].id, v['cargo'].id) for v in data['vinculos']}
            atuais = (
                set(self.instance.vinculos_setor.values_list('setor_id', 'cargo_id'))
                if self.instance else set()
            )
            if novos != atuais and request and not is_admin_org(request.user, org):
                raise PermissionDenied('Apenas a administração pode alterar setores ou cargos.')

        if 'atividades' in data:
            if 'vinculos' in data:
                setores_integrante = {v['setor'].id for v in data['vinculos']}
            elif self.instance:
                setores_integrante = set(self.instance.setores.values_list('id', flat=True))
            else:
                setores_integrante = set()

            invalidas = []
            for atividade in data['atividades']:
                if atividade.organizacao_id != org.id:
                    invalidas.append(f'{atividade.nome} (outra organização)')
                    continue
                setores_atividade = set(atividade.setores.values_list('id', flat=True))
                if setores_atividade and not setores_integrante.intersection(setores_atividade):
                    invalidas.append(atividade.nome)

            if invalidas:
                raise serializers.ValidationError({
                    'atividades': f'Atividades inválidas para os setores do integrante: {", ".join(invalidas)}.'
                })

        return data

    def _sincronizar_vinculos(self, integrante, vinculos):
        desejados = {v['setor'].id: v['cargo'] for v in vinculos}
        for setor_id, cargo in desejados.items():
            MembroSetor.objects.update_or_create(
                integrante=integrante,
                setor_id=setor_id,
                defaults={'cargo': cargo},
            )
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


class UsuarioOrgSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, min_length=6)
    integrante_id = serializers.PrimaryKeyRelatedField(
        queryset=Integrante.objects.all(),
        source='integrante_obj',
        required=False,
        allow_null=True,
    )
    integrante_nome = serializers.SerializerMethodField()
    compartilhado = serializers.SerializerMethodField()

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
            'compartilhado',
        ]
        read_only_fields = ['id', 'is_superuser', 'integrante_nome', 'compartilhado']

    def _integrante_na_org(self, user):
        org = self.context['organizacao']
        return Integrante.objects.filter(organizacao=org, usuario=user).first()

    def get_integrante_nome(self, obj):
        i = self._integrante_na_org(obj)
        return i.nome if i else None

    def get_compartilhado(self, obj):
        org = self.context['organizacao']
        return Integrante.objects.filter(usuario=obj).exclude(organizacao=org).exists()

    def to_representation(self, instance):
        data = super().to_representation(instance)
        i = self._integrante_na_org(instance)
        data['integrante_id'] = i.id if i else None
        return data

    def validate_integrante_id(self, integrante):
        if integrante is None:
            return None
        org = self.context['organizacao']
        if integrante.organizacao_id != org.id:
            raise serializers.ValidationError('Este integrante não pertence a esta organização.')
        if integrante.usuario_id and (self.instance is None or integrante.usuario_id != self.instance.id):
            raise serializers.ValidationError('Este integrante já está vinculado a outro usuário.')
        request = self.context.get('request')
        if integrante_e_admin(integrante) and not is_admin_org(request.user, org):
            raise PermissionDenied('Apenas a administração pode vincular contas a um administrador.')
        return integrante

    def validate(self, attrs):
        request = self.context.get('request')
        org = self.context['organizacao']

        if self.instance is None:
            if not attrs.get('password'):
                raise serializers.ValidationError({'password': 'Informe uma senha (mínimo 6 caracteres).'})
            if not attrs.get('integrante_obj'):
                raise serializers.ValidationError({'integrante_id': 'Vincule o novo usuário a um integrante desta organização.'})
        elif request and not request.user.is_superuser:
            if self.instance.is_superuser:
                raise PermissionDenied('Apenas superusuários podem alterar contas de superusuário.')
            campos_globais = {'username', 'email', 'password', 'is_active'}
            if self.get_compartilhado(self.instance) and campos_globais.intersection(attrs.keys()):
                raise PermissionDenied(
                    'Esta conta também é usada em outra organização; apenas superusuários podem alterar dados globais de login.'
                )
            if is_admin_org(self.instance, org) and not is_admin_org(request.user, org):
                raise PermissionDenied('Apenas a administração pode alterar a conta de um administrador.')
        return attrs

    def create(self, validated_data):
        password = validated_data.pop('password')
        integrante = validated_data.pop('integrante_obj')
        user = User.objects.create_user(password=password, **validated_data)
        integrante.usuario = user
        integrante.save(update_fields=['usuario'])
        return user

    def update(self, instance, validated_data):
        org = self.context['organizacao']
        password = validated_data.pop('password', None)
        integrante = validated_data.pop('integrante_obj', _NAO_ENVIADO)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()

        if integrante is not _NAO_ENVIADO:
            Integrante.objects.filter(organizacao=org, usuario=instance).update(usuario=None)
            if integrante is not None:
                integrante.usuario = instance
                integrante.save(update_fields=['usuario'])
        return instance


class EventoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Evento
        fields = ['id', 'atividade', 'data', 'horario', 'presentes', 'dados_extras']

    def validate_atividade(self, atividade):
        if atividade.organizacao_id != self.context['organizacao'].id:
            raise serializers.ValidationError('A atividade deve pertencer a esta organização.')
        return atividade

    def validate(self, data):
        org = self.context['organizacao']
        if 'presentes' in data:
            atividade = data.get('atividade') or (self.instance.atividade if self.instance else None)
            setores_atividade = set(atividade.setores.values_list('id', flat=True)) if atividade else set()
            invalidos = []

            for integrante in data['presentes']:
                if integrante.organizacao_id != org.id:
                    invalidos.append(f'{integrante.nome} (outra organização)')
                    continue
                if setores_atividade:
                    setores_integrante = set(integrante.setores.values_list('id', flat=True))
                    if not setores_integrante.intersection(setores_atividade):
                        invalidos.append(integrante.nome)

            if invalidos:
                raise serializers.ValidationError({
                    'presentes': f'Participantes inválidos para este evento: {", ".join(invalidos)}.'
                })
        return data 