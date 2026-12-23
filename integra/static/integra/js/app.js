function atualizarSessao() {
    const logado = Api.isAuthenticated();
    document.getElementById('login-screen').classList.toggle('oculto', logado);
    document.getElementById('app-shell').classList.toggle('oculto', !logado);

    if (logado) {
        carregarTudo();
    }
}

function aplicarPermissoesUI() {
    const diretoria = isDiretoria();
    const coordenador = isCoordenador();

    document.getElementById('nav-usuarios').classList.toggle('oculto', !diretoria);
    document.getElementById('btn-nova-aba').classList.toggle('oculto', !podeGerenciarAbas());
    document.getElementById('btn-novo-setor').classList.toggle('oculto', !diretoria);
    document.getElementById('btn-nova-atividade').classList.toggle('oculto', !(diretoria || coordenador));

    const userInfo = document.getElementById('sidebar-user-info');
    if (state.me) {
        const papel = diretoria ? 'Diretoria' : (coordenador ? 'Coordenador' : 'Trabalhador');
        const nome = state.me.integrante_nome || state.me.username;
        userInfo.innerHTML = `<strong>${esc(nome)}</strong><br>${papel}`;
    } else {
        userInfo.innerHTML = '';
    }
}

function mudarView(viewName) {
    if (viewName === 'usuarios' && !isDiretoria()) {
        viewName = 'dashboard';
    }
    state.view = viewName;

    if (viewName.startsWith('custom-')) {
        const abaId = Number(viewName.replace('custom-', ''));
        const aba = state.abas.find((a) => a.id === abaId);
        document.getElementById('topbar-title').textContent = aba ? aba.nome : 'Aba';
    } else {
        document.getElementById('topbar-title').textContent = TITLES[viewName] || 'Integra';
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

async function carregarTudo() {
    try {
        const [me, setores, atividades, integrantes, eventos, abas] = await Promise.all([
            Api.request('/api/me/'),
            Api.fetchAll('/api/setores/'),
            Api.fetchAll('/api/atividades/'),
            Api.fetchAll('/api/integrantes/'),
            Api.fetchAll('/api/eventos/'),
            Api.fetchAll('/api/abas/'),
        ]);

        state.me = me;
        state.setores = setores.sort((a, b) => a.nome.localeCompare(b.nome));
        state.atividades = atividades.sort((a, b) => a.nome.localeCompare(b.nome));
        state.integrantes = integrantes.sort((a, b) => a.nome.localeCompare(b.nome));
        state.eventos = eventos.sort((a, b) => `${b.data} ${b.horario}`.localeCompare(`${a.data} ${a.horario}`));
        state.abas = abas.sort((a, b) => (a.ordem - b.ordem) || (a.id - b.id));

        state.usuarios = me.is_diretoria
            ? (await Api.fetchAll('/api/usuarios/')).sort((a, b) => a.username.localeCompare(b.username))
            : [];

        aplicarPermissoesUI();
        preencherFiltrosSelect();
        renderSidebarAbas();
        renderViewAtual();
    } catch (err) {
        showToast(err.message, 'error');
    }
}

function preencherFiltrosSelect() {
    const optsSetores = '<option value="">Todos os setores</option>' +
        state.setores.map((s) => `<option value="${s.id}">${esc(s.nome)}</option>`).join('');

    const selIntSetor = document.getElementById('filtro-int-setor');
    const valInt = selIntSetor.value;
    selIntSetor.innerHTML = optsSetores;
    selIntSetor.value = valInt;

    const selAtivSetor = document.getElementById('filtro-ativ-setor');
    const valAtiv = selAtivSetor.value;
    selAtivSetor.innerHTML = optsSetores + '<option value="ABERTA">Abertas a todos (sem setor)</option>';
    selAtivSetor.value = valAtiv;

    const selEvAtiv = document.getElementById('filtro-ev-atividade');
    const valEv = selEvAtiv.value;
    selEvAtiv.innerHTML = '<option value="">Todas as atividades</option>' +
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
    else if (state.view.startsWith('custom-')) {
        renderAbaPersonalizada(Number(state.view.replace('custom-', '')));
    }
}

document.addEventListener('DOMContentLoaded', () => {
    Api.onUnauthorized = () => {
        showToast('Sua sessão expirou. Entre novamente.', 'info');
        atualizarSessao();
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
            atualizarSessao();
            showToast('Bem-vindo ao Integra!', 'success');
        } catch (err) {
            erro.textContent = err.message;
        }
    });

    document.getElementById('btn-logout').addEventListener('click', () => {
        Api.clearTokens();
        state.me = null;
        state.abaBusca = '';
        state.abas = [];
        state.usuarios = [];
        document.getElementById('busca-abas-sidebar').value = '';
        mudarView('dashboard');
        atualizarSessao();
    });

    document.getElementById('btn-refresh-all').addEventListener('click', async () => {
        await carregarTudo();
        showToast('Dados atualizados.', 'info');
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
    document.getElementById('modal-backdrop').addEventListener('click', (e) => {
        if (e.target.id === 'modal-backdrop') closeModal();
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
    document.getElementById('btn-nova-aba').addEventListener('click', () => abrirModalNovaAba());

    atualizarSessao();
});