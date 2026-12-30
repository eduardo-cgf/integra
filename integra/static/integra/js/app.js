function mostrarTela(modo, mensagem = '') {
    document.getElementById('login-screen').classList.toggle('oculto', modo !== 'login');
    document.getElementById('access-denied-screen').classList.toggle('oculto', modo !== 'denied');
    document.getElementById('app-shell').classList.toggle('oculto', modo !== 'app');
    if (modo === 'denied' && mensagem) {
        document.getElementById('denied-message').textContent = mensagem;
    }
}

function atualizarSessao() {
    const logado = Api.isAuthenticated();
    if (!logado) {
        mostrarTela('login');
        return;
    }
    carregarTudo();
}

function aplicarPermissoesUI() {
    const admin = isAdmin();
    const gerAtiv = podeGerenciarAtividades();
    const gerUsr = podeGerenciarUsuarios();
    const gerAbas = podeGerenciarAbas() && moduloAtivo('abas_personalizadas');

    document.getElementById('nav-usuarios').classList.toggle('oculto', !gerUsr);
    document.getElementById('nav-cargos').classList.toggle('oculto', !admin);
    document.getElementById('nav-configuracoes').classList.toggle('oculto', !admin);
    document.getElementById('btn-vincular-usuario').classList.toggle('oculto', !state.me?.is_superuser);
    document.getElementById('btn-nova-aba').classList.toggle('oculto', !gerAbas);
    document.getElementById('btn-novo-setor').classList.toggle('oculto', !admin);
    document.getElementById('btn-nova-atividade').classList.toggle('oculto', !gerAtiv);

    const userInfo = document.getElementById('sidebar-user-info');
    if (state.me) {
        const cargosUnicos = [...new Set((state.me.vinculos || []).map((v) => v.cargo_nome).filter(Boolean))];
        let papel = cargosUnicos.join(', ');
        if (state.me.is_superuser) {
            papel = 'Superusuário';
        } else if (admin) {
            papel = papel ? `${rotulo('admin_label')} · ${papel}` : rotulo('admin_label');
        } else if (!papel) {
            papel = 'Membro';
        }
        const nome = state.me.integrante_nome || state.me.username;
        userInfo.innerHTML = `<strong>${esc(nome)}</strong><br>${esc(papel)}`;
    } else {
        userInfo.innerHTML = '';
    }
}

function mudarView(viewName) {
    if (viewName === 'usuarios' && !podeGerenciarUsuarios()) viewName = 'dashboard';
    if ((viewName === 'cargos' || viewName === 'configuracoes') && !isAdmin()) viewName = 'dashboard';
    if (viewName.startsWith('custom-') && !moduloAtivo('abas_personalizadas')) viewName = 'dashboard';

    state.view = viewName;

    if (viewName.startsWith('custom-')) {
        const abaId = Number(viewName.replace('custom-', ''));
        const aba = state.abas.find((a) => a.id === abaId);
        document.getElementById('topbar-title').textContent = aba ? aba.nome : 'Aba';
    } else {
        document.getElementById('topbar-title').textContent = getTituloView(viewName);
    }

    document.querySelectorAll('.nav-item').forEach((btn) => {
        btn.classList.toggle('active', btn.dataset.view === viewName);
    });
    document.querySelectorAll('.view-section').forEach((sec) => {
        const alvo = viewName.startsWith('custom-') ? 'view-custom' : `view-${viewName}`;
        sec.classList.toggle('oculto', sec.id !== alvo);
    });

    fecharMenuMobile();
    renderViewAtual();
}

function fecharMenuMobile() {
    document.getElementById('sidebar').classList.remove('open');
    document.getElementById('sidebar-overlay').classList.add('oculto');
}

async function carregarConfigPublica() {
    try {
        const cfg = await Api.requestPublic('/api/config/publica/');
        state.config = cfg;
        aplicarConfigVisual();
        aplicarRotulosUI();
    } catch (err) {
        console.error('Erro ao carregar configuração pública:', err);
    }
}

async function carregarTudo() {
    let me;
    try {
        me = await Api.request('/api/me/');
    } catch (err) {
        if (!Api.isAuthenticated()) {
            mostrarTela('login');
            return false;
        }
        if (err instanceof TypeError) { // falha de rede no fetch
            showToast('Sem conexão com o servidor.', 'error');
            return false;
        }
        mostrarTela('denied', err.message || 'Você não tem acesso a esta organização.');
        return false;
    }

    try {
        const primeiraCarga = !state.me;
        state.me = me;
        if (primeiraCarga) {
            mostrarTela('app');
            document.querySelector('.content').classList.add('carregando');
        }
        const [config, cargos, setores, atividades, integrantes, eventos, abas] = await Promise.all([
            Api.request('/api/config/'),
            Api.fetchAll('/api/cargos/'),
            Api.fetchAll('/api/setores/'),
            Api.fetchAll('/api/atividades/'),
            Api.fetchAll('/api/integrantes/'),
            Api.fetchAll('/api/eventos/'),
            Api.fetchAll('/api/abas/'),
        ]);

        state.config = config;
        state.cargos = cargos.sort((a, b) => (a.ordem - b.ordem) || a.nome.localeCompare(b.nome));
        state.setores = setores.sort((a, b) => a.nome.localeCompare(b.nome));
        state.atividades = atividades.sort((a, b) => a.nome.localeCompare(b.nome));
        state.integrantes = integrantes.sort((a, b) => a.nome.localeCompare(b.nome));
        state.eventos = eventos.sort((a, b) =>
            `${b.data} ${b.horario || ''}`.localeCompare(`${a.data} ${a.horario || ''}`)
        );
        state.abas = abas.sort((a, b) => (a.ordem - b.ordem) || (a.id - b.id));

        state.usuarios = me.pode_gerenciar_usuarios
            ? (await Api.fetchAll('/api/usuarios/')).sort((a, b) => a.username.localeCompare(b.username))
            : [];

        mostrarTela('app');
        aplicarConfigVisual();
        aplicarRotulosUI();
        aplicarPermissoesUI();
        preencherFiltrosSelect();
        renderSidebarAbas();

        if (state.view.startsWith('custom-') && !moduloAtivo('abas_personalizadas')) {
            mudarView('dashboard');
        } else {
            renderViewAtual();
        }
        return true;
    } catch (err) {
        showToast(err.message, 'error');
        return false;
    }
    finally {
        document.querySelector('.content').classList.remove('carregando');
    }
}

function preencherFiltrosSelect() {
    const rSet = rotulo('setor').toLowerCase();
    const rSets = rotulo('setores').toLowerCase();
    const rAtivs = rotulo('atividades').toLowerCase();

    const optsSetores = `<option value="">Todos os ${esc(rSets)}</option>` +
        state.setores.map((s) => `<option value="${s.id}">${esc(s.nome)}</option>`).join('');

    const selIntSetor = document.getElementById('filtro-int-setor');
    const valInt = selIntSetor.value;
    selIntSetor.innerHTML = optsSetores;
    selIntSetor.value = valInt;

    const selAtivSetor = document.getElementById('filtro-ativ-setor');
    const valAtiv = selAtivSetor.value;
    selAtivSetor.innerHTML = optsSetores + `<option value="ABERTA">Abertas a todos (sem ${esc(rSet)})</option>`;
    selAtivSetor.value = valAtiv;

    const selEvAtiv = document.getElementById('filtro-ev-atividade');
    const valEv = selEvAtiv.value;
    selEvAtiv.innerHTML = `<option value="">Todas as ${esc(rAtivs)}</option>` +
        state.atividades.map((a) => `<option value="${a.id}">${esc(a.nome)}</option>`).join('');
    selEvAtiv.value = valEv;
}

function renderViewAtual() {
    if (state.view === 'dashboard') renderDashboard();
    else if (state.view === 'integrantes') renderIntegrantes();
    else if (state.view === 'setores') renderSetores();
    else if (state.view === 'atividades') renderAtividades();
    else if (state.view === 'eventos') renderEventos();
    else if (state.view === 'usuarios') renderUsuarios();
    else if (state.view === 'cargos') renderCargos();
    else if (state.view === 'configuracoes') renderConfiguracoes();
    else if (state.view.startsWith('custom-')) {
        renderAbaPersonalizada(Number(state.view.replace('custom-', '')));
    }
}

function realizarLogout() {
    Api.clearTokens();
    state.me = null;
    state.abaBusca = '';
    state.cargos = [];
    state.setores = [];
    state.atividades = [];
    state.integrantes = [];
    state.eventos = [];
    state.abas = [];
    state.usuarios = [];
    document.getElementById('busca-abas-sidebar').value = '';
    state.view = 'dashboard';
    mostrarTela('login');
}

document.addEventListener('DOMContentLoaded', async () => {
    ativarTabelasResponsivas();
    
    Api.onUnauthorized = () => {
        showToast('Sua sessão expirou. Entre novamente.', 'info');
        mostrarTela('login');
    };

    document.getElementById('busca-abas-sidebar').addEventListener('input', (e) => {
        state.abaBusca = e.target.value;
        renderSidebarAbas();
    });

    document.getElementById('login-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const erro = document.getElementById('login-error');
        erro.textContent = '';

        try {
            await Api.login(
                document.getElementById('login-username').value.trim(),
                document.getElementById('login-password').value
            );
            document.getElementById('login-password').value = '';
            await carregarTudo();
            if (state.me) {
                showToast(`Bem-vindo ao ${state.config?.nome_sistema || 'Integra'}!`, 'success');
            }
        } catch (err) {
            erro.textContent = err.message;
        }
    });

    document.getElementById('btn-logout').addEventListener('click', realizarLogout);
    document.getElementById('btn-denied-logout').addEventListener('click', realizarLogout);

    document.getElementById('btn-refresh-all').addEventListener('click', async () => {
        if (await carregarTudo()) {
            showToast('Dados atualizados.', 'info');
        }
    });

    document.querySelectorAll('.nav-item').forEach((btn) => {
        btn.addEventListener('click', () => mudarView(btn.dataset.view));
    });

    document.getElementById('btn-menu-mobile').addEventListener('click', () => {
        document.getElementById('sidebar').classList.toggle('open');
        document.getElementById('sidebar-overlay').classList.toggle('oculto');
    });
    document.getElementById('sidebar-overlay').addEventListener('click', fecharMenuMobile);

    document.getElementById('btn-modal-close').addEventListener('click', closeModal);
    document.addEventListener('keydown', (e) => {
        const aberto = !document.getElementById('modal-backdrop').classList.contains('oculto');
        if (e.key === 'Escape' && aberto) closeModal();
    });

    document.getElementById('filtro-int-busca').addEventListener('input', renderIntegrantes);
    document.getElementById('filtro-int-setor').addEventListener('change', renderIntegrantes);
    document.getElementById('filtro-ativ-setor').addEventListener('change', renderAtividades);
    document.getElementById('filtro-ev-atividade').addEventListener('change', renderEventos);
    document.getElementById('filtro-usr-busca').addEventListener('input', renderUsuarios);

    document.getElementById('btn-novo-integrante').addEventListener('click', () => abrirModalIntegrante());
    document.getElementById('btn-novo-setor').addEventListener('click', () => abrirModalSetor());
    document.getElementById('btn-nova-atividade').addEventListener('click', () => abrirModalAtividade());
    document.getElementById('btn-novo-evento').addEventListener('click', () => abrirModalEvento());
    document.getElementById('btn-novo-usuario').addEventListener('click', () => abrirModalUsuario());
    document.getElementById('btn-vincular-usuario').addEventListener('click', () => abrirModalVincularUsuario());
    document.getElementById('btn-novo-cargo').addEventListener('click', () => abrirModalCargo());
    document.getElementById('btn-nova-aba').addEventListener('click', () => abrirModalNovaAba());

    await carregarConfigPublica();
    atualizarSessao();
});