def default_paleta_cores():
    return [
        {'hex': '#0077b6', 'nome': 'Azul'},
        {'hex': '#76b82a', 'nome': 'Verde'},
        {'hex': '#ffc200', 'nome': 'Amarelo'},
        {'hex': '#6b5ba6', 'nome': 'Roxo'},
        {'hex': '#d61a1a', 'nome': 'Vermelho'},
        {'hex': '#f27d0c', 'nome': 'Laranja'},
    ]


def default_rotulos():
    return {
        'integrante': 'Integrante',
        'integrantes': 'Integrantes',
        'setor': 'Setor',
        'setores': 'Setores',
        'atividade': 'Atividade',
        'atividades': 'Atividades',
        'evento': 'Evento',
        'eventos': 'Eventos & Chamada',
        'anjo': 'Anjo',
        'chamada': 'Chamada',
        'painel_titulo': 'Painel da Organização',
        'admin_label': 'Administração',
    }


def default_modulos_ativos():
    return {
        'anjo': False,
        'aniversariantes': True,
        'chamada': True,
        'abas_personalizadas': True,
    }


PRESETS_ORGANIZACAO = {
    'MOCIDADE': {
        'subtitulo': 'Gestão da Mocidade',
        'tagline': 'De coração pra você!',
        'descricao_inicio': (
            'Promover a formação moral, cultural e fraterna da juventude por meio '
            'do estudo, da caridade, da convivência e das atividades do grupo.'
        ),
        'rotulos': {
            **default_rotulos(),
            'painel_titulo': 'Painel da Mocidade',
            'admin_label': 'Diretoria',
        },
        'modulos_ativos': {
            'anjo': True,
            'aniversariantes': True,
            'chamada': True,
            'abas_personalizadas': True,
        },
        'setor_admin': 'Diretoria',
        'cargos': [
            {'nome': 'Trabalhador', 'ordem': 1},
            {
                'nome': 'Coordenador',
                'ordem': 2,
                'pode_gerenciar_atividades': True,
                'pode_gerenciar_abas': True,
            },
        ],
    },
    'EM_BRANCO': {
        'subtitulo': 'Gestão Organizacional',
        'tagline': '',
        'descricao_inicio': 'Configure nome, logo, cores e rótulos nas Configurações.',
        'rotulos': {
            'integrante': 'Membro',
            'integrantes': 'Membros',
            'setor': 'Setor',
            'setores': 'Setores',
            'atividade': 'Atividade',
            'atividades': 'Atividades',
            'evento': 'Evento',
            'eventos': 'Eventos & Presença',
            'anjo': 'Responsável',
            'chamada': 'Presença',
            'painel_titulo': 'Painel',
            'admin_label': 'Administração',
        },
        'modulos_ativos': {
            'anjo': False,
            'aniversariantes': False,
            'chamada': True,
            'abas_personalizadas': True,
        },
        'setor_admin': 'Administração',
        'cargos': [
            {'nome': 'Membro', 'ordem': 1},
            {
                'nome': 'Administrador',
                'ordem': 2,
                'is_admin_geral': True,
                'pode_gerenciar_atividades': True,
                'pode_gerenciar_abas': True,
                'pode_gerenciar_usuarios': True,
            },
        ],
    },
}


def aplicar_preset_organizacao(organizacao, preset=None, criar_setor_admin=True):
    from .models import Cargo, ConfigOrganizacao, Setor

    chave = preset or organizacao.preset_inicial or 'EM_BRANCO'
    dados = PRESETS_ORGANIZACAO.get(chave, PRESETS_ORGANIZACAO['EM_BRANCO'])

    ConfigOrganizacao.objects.get_or_create(
        organizacao=organizacao,
        defaults={
            'nome_sistema': 'Integra',
            'subtitulo': dados['subtitulo'],
            'tagline': dados['tagline'],
            'descricao_inicio': dados['descricao_inicio'],
            'paleta_cores': default_paleta_cores(),
            'rotulos': dict(dados['rotulos']),
            'modulos_ativos': dict(dados['modulos_ativos']),
        },
    )

    for c in dados['cargos']:
        Cargo.objects.get_or_create(
            organizacao=organizacao,
            nome=c['nome'],
            defaults={
                'ordem': c.get('ordem', 0),
                'is_admin_geral': c.get('is_admin_geral', False),
                'pode_gerenciar_atividades': c.get('pode_gerenciar_atividades', False),
                'pode_gerenciar_abas': c.get('pode_gerenciar_abas', False),
                'pode_gerenciar_usuarios': c.get('pode_gerenciar_usuarios', False),
            },
        )

    if criar_setor_admin:
        Setor.objects.get_or_create(
            organizacao=organizacao,
            nome=dados['setor_admin'],
            defaults={'is_diretoria': True, 'descricao': 'Setor administrativo com acesso total.'},
        )