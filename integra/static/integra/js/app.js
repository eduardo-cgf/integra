const MEAC_BADGES = ['badge-blue', 'badge-green', 'badge-yellow', 'badge-purple', 'badge-red', 'badge-orange'];
const MEAC_BORDERS = ['#0077b6', '#76b82a', '#ffc200', '#6b5ba6', '#d61a1a', '#f27d0c'];

const state = {
    view: 'dashboard',
    setores: [],
    atividades: [],
    integrantes: [],
    eventos: [],
    abas: [],
};

const TITLES = {
    dashboard: 'Painel da Mocidade',
    integrantes: 'Integrantes',
    setores: 'Setores',
    atividades: 'Atividades',
    eventos: 'Eventos & Chamada',
};

const CORES_ABA_MEAC = [
    { hex: '#0077b6', nome: 'Azul' },
    { hex: '#76b82a', nome: 'Verde' },
    { hex: '#ffc200', nome: 'Amarelo' },
    { hex: '#6b5ba6', nome: 'Roxo' },
    { hex: '#d61a1a', nome: 'Vermelho' },
    { hex: '#f27d0c', nome: 'Laranja' },
];

const LABELS_TIPO_ABA = {
    CONTEUDO: 'Painel / Conteúdo livre',
    LISTA: 'Lista / Checklist de demandas',
    LINK: 'Link externo',
};

const LABELS_CARGO = {
    COORDENADOR: 'Coordenador',
    TRABALHADOR: 'Trabalhador',
};

// TODO: trocar pela permissão real da Diretoria quando criarmos o endpoint /api/me/
function podeGerenciarAbas() {
    return true;
}

// ---------- UTILITÁRIOS ----------

function esc(str) {
    return String(str ?? '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

function formatarData(isoDate) {
    if (!isoDate) return '-';
    const [ano, mes, dia] = isoDate.split('-');
    return dia && mes && ano ? `${dia}/${mes}/${ano}` : isoDate;
}

function formatarHora(horaStr) {
    if (!horaStr) return '-';
    return horaStr.slice(0, 5);
}

function badgeSetor(setorId) {
    const setor = state.setores.find((s) => s.id === setorId);
    const nome = setor ? setor.nome : `Setor #${setorId}`;
    const classe = MEAC_BADGES[setorId % MEAC_BADGES.length];
    return `<span class="badge ${classe}">${esc(nome)}</span>`;
}

function showToast(msg, tipo = 'info') {
    const container = document.getElementById('toast-container');
    const el = document.createElement('div');
    el.className = `toast toast-${tipo}`;
    el.textContent = msg;
    container.appendChild(el);
    setTimeout(() => el.remove(), 4000);
}

function openModal(titulo, html) {
    document.getElementById('modal-title').textContent = titulo;
    document.getElementById('modal-body').innerHTML = html;
    document.getElementById('modal-backdrop').classList.remove('oculto');
}

function closeModal() {
    document.getElementById('modal-backdrop').classList.add('oculto');
    document.getElementById('modal-body').innerHTML = '';
}

// ---------- NAVEGAÇÃO E SESSÃO ----------

function atualizarSessao() {
    const logado = Api.isAuthenticated();
    document.getElementById('login-screen').classList.toggle('oculto', logado);
    document.getElementById('app-shell').classList.toggle('oculto', !logado);

    if (logado) {
        carregarTudo();
    }
}

function mudarView(viewName) {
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
    if (state.view.startsWith('custom-')) {
        renderAbaPersonalizada(Number(state.view.replace('custom-', '')));
    }
}

function fecharMenuMobile() {
    document.getElementById('sidebar').classList.remove('open');
    document.getElementById('sidebar-overlay').classList.add('oculto');
}

async function carregarTudo() {
    try {
        const [setores, atividades, integrantes, eventos, abas] = await Promise.all([
            Api.fetchAll('/api/setores/'),
            Api.fetchAll('/api/atividades/'),
            Api.fetchAll('/api/integrantes/'),
            Api.fetchAll('/api/eventos/'),
            Api.fetchAll('/api/abas/'),
        ]);

        state.setores = setores.sort((a, b) => a.nome.localeCompare(b.nome));
        state.atividades = atividades.sort((a, b) => a.nome.localeCompare(b.nome));
        state.integrantes = integrantes.sort((a, b) => a.nome.localeCompare(b.nome));
        state.eventos = eventos.sort((a, b) => `${b.data} ${b.horario}`.localeCompare(`${a.data} ${a.horario}`));
        state.abas = abas.sort((a, b) => (a.ordem - b.ordem) || (a.id - b.id));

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
    if (state.view === 'integrantes') renderIntegrantes();
    if (state.view === 'setores') renderSetores();
    if (state.view === 'atividades') renderAtividades();
    if (state.view === 'eventos') renderEventos();
}

// ---------- 1. DASHBOARD ----------

function renderDashboard() {
    document.getElementById('stat-integrantes').textContent = state.integrantes.length;
    document.getElementById('stat-setores').textContent = state.setores.length;
    document.getElementById('stat-atividades').textContent = state.atividades.length;
    document.getElementById('stat-eventos').textContent = state.eventos.length;

    // Aniversariantes do mês atual
    const hoje = new Date();
    const mesAtual = hoje.getMonth() + 1;
    const diaAtual = hoje.getDate();

    const aniv = state.integrantes
        .filter((i) => i.data_aniversario && Number(i.data_aniversario.split('-')[1]) === mesAtual)
        .sort((a, b) => Number(a.data_aniversario.split('-')[2]) - Number(b.data_aniversario.split('-')[2]));

    const listaAniv = document.getElementById('lista-aniversariantes');
    if (aniv.length === 0) {
        listaAniv.innerHTML = '<div class="empty-state">Nenhum aniversariante neste mês.</div>';
    } else {
        listaAniv.innerHTML = `<ul class="list-clean">${aniv.map((i) => {
            const dia = Number(i.data_aniversario.split('-')[2]);
            const ehHoje = dia === diaAtual;
            return `
                <li>
                    <div>
                        <strong>${esc(i.nome)}</strong>
                        ${ehHoje ? '<span class="badge badge-orange">Hoje!</span>' : ''}
                    </div>
                    <span class="badge badge-blue">Dia ${String(dia).padStart(2, '0')}</span>
                </li>`;
        }).join('')}</ul>`;
    }

    // Próximos eventos (a partir de hoje)
    const hojeIso = `${hoje.getFullYear()}-${String(mesAtual).padStart(2, '0')}-${String(diaAtual).padStart(2, '0')}`;
    const proximos = state.eventos
        .filter((e) => e.data >= hojeIso)
        .sort((a, b) => `${a.data} ${a.horario}`.localeCompare(`${b.data} ${b.horario}`))
        .slice(0, 5);

    const listaEv = document.getElementById('lista-proximos-eventos');
    if (proximos.length === 0) {
        listaEv.innerHTML = '<div class="empty-state">Nenhum evento futuro agendado.</div>';
    } else {
        listaEv.innerHTML = `<ul class="list-clean">${proximos.map((ev) => {
            const ativ = state.atividades.find((a) => a.id === ev.atividade);
            return `
                <li>
                    <div>
                        <strong>${esc(ativ ? ativ.nome : `Atividade #${ev.atividade}`)}</strong><br>
                        <small style="color:var(--text-muted)">${formatarData(ev.data)} às ${formatarHora(ev.horario)}</small>
                    </div>
                    <button class="btn btn-sm btn-outline" onclick="abrirModalChamada(${ev.id})">
                        Chamada (${(ev.presentes || []).length})
                    </button>
                </li>`;
        }).join('')}</ul>`;
    }
}

// ---------- 2. INTEGRANTES ----------

function renderIntegrantes() {
    const busca = document.getElementById('filtro-int-busca').value.trim().toLowerCase();
    const setorFiltro = document.getElementById('filtro-int-setor').value;

    const filtrados = state.integrantes.filter((i) => {
        const matchBusca = !busca ||
            (i.nome || '').toLowerCase().includes(busca) ||
            (i.email || '').toLowerCase().includes(busca) ||
            (i.celular || '').toLowerCase().includes(busca);
        const matchSetor = !setorFiltro || (i.setores || []).includes(Number(setorFiltro));
        return matchBusca && matchSetor;
    });

    const tbody = document.getElementById('tbody-integrantes');
    if (filtrados.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="empty-state">Nenhum integrante encontrado.</td></tr>';
        return;
    }

    tbody.innerHTML = filtrados.map((i) => {
        const anjo = state.integrantes.find((a) => a.id === i.anjo);
        const setoresHtml = (i.setores || []).length
            ? i.setores.map(badgeSetor).join('')
            : '<span class="badge badge-gray">Sem setor</span>';

        return `
            <tr>
                <td>
                    <strong>${esc(i.nome)}</strong><br>
                    <small style="color:var(--text-muted)">${esc(i.email || 'Sem e-mail')}</small>
                </td>
                <td>${esc(i.celular || '-')}</td>
                <td>${formatarData(i.data_aniversario)}</td>
                <td>${anjo ? `<span class="badge badge-purple">${esc(anjo.nome)}</span>` : '-'}</td>
                <td>${setoresHtml}</td>
                <td>
                    <div style="display:flex;gap:0.4rem;">
                        <button class="btn btn-sm btn-outline" onclick="abrirModalIntegrante(${i.id})">Editar</button>
                        <button class="btn btn-sm btn-danger-outline" onclick="excluirIntegrante(${i.id})">Excluir</button>
                    </div>
                </td>
            </tr>`;
    }).join('');
}

function abrirModalIntegrante(id = null) {
    const item = id ? state.integrantes.find((i) => i.id === id) : null;
    const setoresMarcados = new Set(item ? item.setores : []);
    const atividadesMarcadas = new Set(item ? item.atividades : []);

    const opcoesAnjo = '<option value="">Nenhum</option>' + state.integrantes
        .filter((i) => !item || i.id !== item.id)
        .map((i) => `<option value="${i.id}" ${item && item.anjo === i.id ? 'selected' : ''}>${esc(i.nome)}</option>`)
        .join('');

    const html = `
        <form id="form-integrante">
            <div class="form-group">
                <label class="field-label">Nome completo *</label>
                <input type="text" id="int-nome" required value="${esc(item?.nome || '')}">
            </div>
            <div class="form-row">
                <div class="form-group">
                    <label class="field-label">Data de aniversário *</label>
                    <input type="date" id="int-aniversario" required value="${esc(item?.data_aniversario || '')}">
                </div>
                <div class="form-group">
                    <label class="field-label">Celular</label>
                    <input type="text" id="int-celular" placeholder="(62) 99999-0000" value="${esc(item?.celular || '')}">
                </div>
            </div>
            <div class="form-row">
                <div class="form-group">
                    <label class="field-label">E-mail</label>
                    <input type="email" id="int-email" value="${esc(item?.email || '')}">
                </div>
                <div class="form-group">
                    <label class="field-label">Anjo (acolhimento)</label>
                    <select id="int-anjo">${opcoesAnjo}</select>
                </div>
            </div>
            <div class="form-group">
                <label class="field-label">Setores</label>
                <div class="check-grid" id="int-setores-grid">
                    ${state.setores.map((s) => `
                        <label class="check-item">
                            <input type="checkbox" name="int-setor" value="${s.id}" ${setoresMarcados.has(s.id) ? 'checked' : ''}>
                            <span>${esc(s.nome)}</span>
                        </label>
                    `).join('') || '<span style="color:var(--text-muted)">Cadastre setores primeiro.</span>'}
                </div>
            </div>
            <div class="form-group">
                <label class="field-label">Atividades (disponíveis conforme os setores marcados)</label>
                <div class="check-grid" id="int-atividades-grid"></div>
            </div>
            <p id="form-int-erro" class="erro"></p>
            <div class="modal-actions">
                <button type="button" class="btn btn-outline" onclick="closeModal()">Cancelar</button>
                <button type="submit" class="btn btn-primary">${item ? 'Salvar alterações' : 'Cadastrar integrante'}</button>
            </div>
        </form>
    `;

    openModal(item ? 'Editar Integrante' : 'Novo Integrante', html);

    function atualizarAtividadesCompatíveis() {
        const setoresAtuais = new Set(
            Array.from(document.querySelectorAll('input[name="int-setor"]:checked')).map((el) => Number(el.value))
        );
        const grid = document.getElementById('int-atividades-grid');
        if (state.atividades.length === 0) {
            grid.innerHTML = '<span style="color:var(--text-muted)">Nenhuma atividade cadastrada.</span>';
            return;
        }

        grid.innerHTML = state.atividades.map((a) => {
            const compativel = (a.setores || []).some((sid) => setoresAtuais.has(sid));
            const checked = compativel && atividadesMarcadas.has(a.id);
            return `
                <label class="check-item ${compativel ? '' : 'disabled'}" title="${compativel ? '' : 'Marque um setor desta atividade para habilitar'}">
                    <input type="checkbox" name="int-atividade" value="${a.id}" ${checked ? 'checked' : ''} ${compativel ? '' : 'disabled'}>
                    <span>${esc(a.nome)}</span>
                </label>`;
        }).join('');

        grid.querySelectorAll('input[name="int-atividade"]').forEach((cb) => {
            cb.addEventListener('change', () => {
                const aid = Number(cb.value);
                if (cb.checked) atividadesMarcadas.add(aid);
                else atividadesMarcadas.delete(aid);
            });
        });
    }

    document.querySelectorAll('input[name="int-setor"]').forEach((cb) => {
        cb.addEventListener('change', atualizarAtividadesCompatíveis);
    });
    atualizarAtividadesCompatíveis();

    document.getElementById('form-integrante').addEventListener('submit', async (e) => {
        e.preventDefault();
        const erroEl = document.getElementById('form-int-erro');
        erroEl.textContent = '';

        const payload = {
            nome: document.getElementById('int-nome').value.trim(),
            data_aniversario: document.getElementById('int-aniversario').value,
            celular: document.getElementById('int-celular').value.trim() || null,
            email: document.getElementById('int-email').value.trim() || null,
            anjo: document.getElementById('int-anjo').value ? Number(document.getElementById('int-anjo').value) : null,
            setores: Array.from(document.querySelectorAll('input[name="int-setor"]:checked')).map((el) => Number(el.value)),
            atividades: Array.from(document.querySelectorAll('input[name="int-atividade"]:checked')).map((el) => Number(el.value)),
        };

        try {
            if (item) {
                await Api.request(`/api/integrantes/${item.id}/`, { method: 'PATCH', body: payload });
                showToast('Integrante atualizado com sucesso!', 'success');
            } else {
                await Api.request('/api/integrantes/', { method: 'POST', body: payload });
                showToast('Integrante cadastrado com sucesso!', 'success');
            }
            closeModal();
            await carregarTudo();
        } catch (err) {
            erroEl.textContent = err.message;
        }
    });
}

async function excluirIntegrante(id) {
    const item = state.integrantes.find((i) => i.id === id);
    if (!confirm(`Deseja realmente excluir "${item?.nome}"?`)) return;
    try {
        await Api.request(`/api/integrantes/${id}/`, { method: 'DELETE' });
        showToast('Integrante excluído.', 'success');
        await carregarTudo();
    } catch (err) {
        showToast(err.message, 'error');
    }
}

// ---------- 3. SETORES ----------

function renderSetores() {
    const grid = document.getElementById('grid-setores');
    if (state.setores.length === 0) {
        grid.innerHTML = '<div class="card empty-state">Nenhum setor cadastrado.</div>';
        return;
    }

    grid.innerHTML = state.setores.map((s) => {
        const qtdMembros = state.integrantes.filter((i) => (i.setores || []).includes(s.id)).length;
        const qtdAtiv = state.atividades.filter((a) => (a.setores || []).includes(s.id)).length;
        const cor = MEAC_BORDERS[s.id % MEAC_BORDERS.length];

        return `
            <div class="entity-card" style="border-top-color:${cor}">
                <div>
                    <h3>${esc(s.nome)}</h3>
                    <p>${esc(s.descricao || 'Sem descrição cadastrada.')}</p>
                    <div class="entity-meta">
                        <span class="badge badge-blue">${qtdMembros} integrante(s)</span>
                        <span class="badge badge-green">${qtdAtiv} atividade(s)</span>
                    </div>
                </div>
                <div class="entity-actions">
                    <button class="btn btn-sm btn-outline" onclick="abrirModalSetor(${s.id})">Editar</button>
                    <button class="btn btn-sm btn-danger-outline" onclick="excluirSetor(${s.id})">Excluir</button>
                </div>
            </div>`;
    }).join('');
}

function abrirModalSetor(id = null) {
    const item = id ? state.setores.find((s) => s.id === id) : null;
    openModal(item ? 'Editar Setor' : 'Novo Setor', `
        <form id="form-setor">
            <div class="form-group">
                <label class="field-label">Nome do setor *</label>
                <input type="text" id="set-nome" required value="${esc(item?.nome || '')}">
            </div>
            <div class="form-group">
                <label class="field-label">Descrição</label>
                <textarea id="set-descricao">${esc(item?.descricao || '')}</textarea>
            </div>
            <p id="form-set-erro" class="erro"></p>
            <div class="modal-actions">
                <button type="button" class="btn btn-outline" onclick="closeModal()">Cancelar</button>
                <button type="submit" class="btn btn-primary">${item ? 'Salvar alterações' : 'Criar setor'}</button>
            </div>
        </form>
    `);

    document.getElementById('form-setor').addEventListener('submit', async (e) => {
        e.preventDefault();
        const erroEl = document.getElementById('form-set-erro');
        erroEl.textContent = '';

        const payload = {
            nome: document.getElementById('set-nome').value.trim(),
            descricao: document.getElementById('set-descricao').value.trim(),
        };

        try {
            if (item) {
                await Api.request(`/api/setores/${item.id}/`, { method: 'PATCH', body: payload });
                showToast('Setor atualizado!', 'success');
            } else {
                await Api.request('/api/setores/', { method: 'POST', body: payload });
                showToast('Setor criado!', 'success');
            }
            closeModal();
            await carregarTudo();
        } catch (err) {
            erroEl.textContent = err.message;
        }
    });
}

async function excluirSetor(id) {
    const item = state.setores.find((s) => s.id === id);
    if (!confirm(`Deseja excluir o setor "${item?.nome}"?`)) return;
    try {
        await Api.request(`/api/setores/${id}/`, { method: 'DELETE' });
        showToast('Setor excluído.', 'success');
        await carregarTudo();
    } catch (err) {
        showToast(err.message, 'error');
    }
}

// ---------- 4. ATIVIDADES ----------

function renderAtividades() {
    const setorFiltro = document.getElementById('filtro-ativ-setor').value;
    const filtradas = state.atividades.filter((a) => {
        if (!setorFiltro) return true;
        if (setorFiltro === 'ABERTA') return (a.setores || []).length === 0;
        return (a.setores || []).includes(Number(setorFiltro));
    });

    const grid = document.getElementById('grid-atividades');
    if (filtradas.length === 0) {
        grid.innerHTML = '<div class="card empty-state">Nenhuma atividade encontrada.</div>';
        return;
    }

    grid.innerHTML = filtradas.map((a) => {
        const setoresHtml = (a.setores || []).length
            ? a.setores.map(badgeSetor).join('')
            : '<span class="badge badge-orange">Aberta a todos</span>';

        return `
            <div class="entity-card" style="border-top-color:${MEAC_BORDERS[a.id % MEAC_BORDERS.length]}">
                <div>
                    <h3>${esc(a.nome)}</h3>
                    <p>${esc(a.descricao || 'Sem descrição.')}</p>
                    <div class="entity-meta">${setoresHtml}</div>
                </div>
                <div class="entity-actions">
                    <button class="btn btn-sm btn-outline" onclick="abrirModalAtividade(${a.id})">Editar</button>
                    <button class="btn btn-sm btn-danger-outline" onclick="excluirAtividade(${a.id})">Excluir</button>
                </div>
            </div>`;
    }).join('');
}

function abrirModalAtividade(id = null) {
    const item = id ? state.atividades.find((a) => a.id === id) : null;
    const setoresMarcados = new Set(item ? item.setores : []);

    openModal(item ? 'Editar Atividade' : 'Nova Atividade', `
        <form id="form-atividade">
            <div class="form-group">
                <label class="field-label">Nome da atividade *</label>
                <input type="text" id="ativ-nome" required value="${esc(item?.nome || '')}">
            </div>
            <div class="form-group">
                <label class="field-label">Descrição</label>
                <textarea id="ativ-descricao">${esc(item?.descricao || '')}</textarea>
            </div>
            <div class="form-group">
                <label class="field-label">Setores vinculados (deixe vazio para atividade aberta a todos)</label>
                <div class="check-grid">
                    ${state.setores.map((s) => `
                        <label class="check-item">
                            <input type="checkbox" name="ativ-setor" value="${s.id}" ${setoresMarcados.has(s.id) ? 'checked' : ''}>
                            <span>${esc(s.nome)}</span>
                        </label>
                    `).join('')}
                </div>
            </div>
            <p id="form-ativ-erro" class="erro"></p>
            <div class="modal-actions">
                <button type="button" class="btn btn-outline" onclick="closeModal()">Cancelar</button>
                <button type="submit" class="btn btn-primary">${item ? 'Salvar alterações' : 'Criar atividade'}</button>
            </div>
        </form>
    `);

    document.getElementById('form-atividade').addEventListener('submit', async (e) => {
        e.preventDefault();
        const erroEl = document.getElementById('form-ativ-erro');
        erroEl.textContent = '';

        const payload = {
            nome: document.getElementById('ativ-nome').value.trim(),
            descricao: document.getElementById('ativ-descricao').value.trim(),
            setores: Array.from(document.querySelectorAll('input[name="ativ-setor"]:checked')).map((el) => Number(el.value)),
        };

        try {
            if (item) {
                await Api.request(`/api/atividades/${item.id}/`, { method: 'PATCH', body: payload });
                showToast('Atividade atualizada!', 'success');
            } else {
                await Api.request('/api/atividades/', { method: 'POST', body: payload });
                showToast('Atividade criada!', 'success');
            }
            closeModal();
            await carregarTudo();
        } catch (err) {
            erroEl.textContent = err.message;
        }
    });
}

async function excluirAtividade(id) {
    const item = state.atividades.find((a) => a.id === id);
    if (!confirm(`Deseja excluir a atividade "${item?.nome}"?`)) return;
    try {
        await Api.request(`/api/atividades/${id}/`, { method: 'DELETE' });
        showToast('Atividade excluída.', 'success');
        await carregarTudo();
    } catch (err) {
        showToast(err.message, 'error');
    }
}

// ---------- 5. EVENTOS & CHAMADA ----------

function renderEventos() {
    const ativFiltro = document.getElementById('filtro-ev-atividade').value;
    const filtrados = state.eventos.filter((e) => !ativFiltro || e.atividade === Number(ativFiltro));

    const tbody = document.getElementById('tbody-eventos');
    if (filtrados.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" class="empty-state">Nenhum evento encontrado.</td></tr>';
        return;
    }

    tbody.innerHTML = filtrados.map((ev) => {
        const ativ = state.atividades.find((a) => a.id === ev.atividade);
        const setoresAtiv = ativ?.setores || [];
        const setoresHtml = setoresAtiv.length
            ? setoresAtiv.map(badgeSetor).join('')
            : '<span class="badge badge-orange">Geral</span>';

        return `
            <tr>
                <td>
                    <strong>${esc(ativ ? ativ.nome : `Atividade #${ev.atividade}`)}</strong><br>
                    <div>${setoresHtml}</div>
                </td>
                <td>${formatarData(ev.data)}</td>
                <td>${formatarHora(ev.horario)}</td>
                <td><span class="badge badge-green">${(ev.presentes || []).length} presente(s)</span></td>
                <td>
                    <div style="display:flex;gap:0.4rem;flex-wrap:wrap;">
                        <button class="btn btn-sm btn-success" onclick="abrirModalChamada(${ev.id})">Fazer Chamada</button>
                        <button class="btn btn-sm btn-outline" onclick="abrirModalEvento(${ev.id})">Editar</button>
                        <button class="btn btn-sm btn-danger-outline" onclick="excluirEvento(${ev.id})">Excluir</button>
                    </div>
                </td>
            </tr>`;
    }).join('');
}

function abrirModalEvento(id = null) {
    const item = id ? state.eventos.find((e) => e.id === id) : null;
    if (state.atividades.length === 0) {
        showToast('Cadastre ao menos uma atividade antes de criar um evento.', 'error');
        return;
    }

    const opcoesAtiv = state.atividades.map((a) =>
        `<option value="${a.id}" ${item && item.atividade === a.id ? 'selected' : ''}>${esc(a.nome)}</option>`
    ).join('');

    openModal(item ? 'Editar Evento' : 'Novo Evento', `
        <form id="form-evento">
            <div class="form-group">
                <label class="field-label">Atividade *</label>
                <select id="ev-atividade" required>${opcoesAtiv}</select>
            </div>
            <div class="form-row">
                <div class="form-group">
                    <label class="field-label">Data *</label>
                    <input type="date" id="ev-data" required value="${esc(item?.data || '')}">
                </div>
                <div class="form-group">
                    <label class="field-label">Horário *</label>
                    <input type="time" id="ev-horario" required value="${esc(item ? formatarHora(item.horario) : '15:00')}">
                </div>
            </div>
            <p id="form-ev-erro" class="erro"></p>
            <div class="modal-actions">
                <button type="button" class="btn btn-outline" onclick="closeModal()">Cancelar</button>
                <button type="submit" class="btn btn-primary">${item ? 'Salvar alterações' : 'Agendar evento'}</button>
            </div>
        </form>
    `);

    document.getElementById('form-evento').addEventListener('submit', async (e) => {
        e.preventDefault();
        const erroEl = document.getElementById('form-ev-erro');
        erroEl.textContent = '';

        const horarioRaw = document.getElementById('ev-horario').value;
        const payload = {
            atividade: Number(document.getElementById('ev-atividade').value),
            data: document.getElementById('ev-data').value,
            horario: horarioRaw.length === 5 ? `${horarioRaw}:00` : horarioRaw,
        };

        try {
            if (item) {
                await Api.request(`/api/eventos/${item.id}/`, { method: 'PATCH', body: payload });
                showToast('Evento atualizado!', 'success');
            } else {
                await Api.request('/api/eventos/', { method: 'POST', body: { ...payload, presentes: [] } });
                showToast('Evento agendado! Agora você já pode fazer a chamada.', 'success');
            }
            closeModal();
            await carregarTudo();
        } catch (err) {
            erroEl.textContent = err.message;
        }
    });
}

function abrirModalChamada(eventoId) {
    const evento = state.eventos.find((e) => e.id === eventoId);
    if (!evento) return;

    const ativ = state.atividades.find((a) => a.id === evento.atividade);
    const setoresAtiv = ativ?.setores || [];
    const presentesSet = new Set(evento.presentes || []);

    const elegiveis = setoresAtiv.length === 0
        ? state.integrantes
        : state.integrantes.filter((i) => (i.setores || []).some((sid) => setoresAtiv.includes(sid)));

    const nomesSetores = setoresAtiv
        .map((sid) => state.setores.find((s) => s.id === sid)?.nome)
        .filter(Boolean)
        .join(', ');

    const avisoRegra = setoresAtiv.length === 0
        ? 'Atividade aberta: todos os integrantes da mocidade podem participar.'
        : `Restrito aos setores da atividade: ${nomesSetores}.`;

    openModal(`Chamada — ${ativ ? ativ.nome : 'Evento'} (${formatarData(evento.data)})`, `
        <div class="info-box">${esc(avisoRegra)}</div>
        <div class="toolbar">
            <input type="text" id="chamada-busca" placeholder="Filtrar integrante pelo nome...">
            <button type="button" class="btn btn-sm btn-outline" id="btn-marcar-todos">Marcar todos</button>
            <button type="button" class="btn btn-sm btn-outline" id="btn-desmarcar-todos">Limpar</button>
        </div>
        <p style="margin:0 0 0.5rem;font-size:0.88rem;font-weight:700;color:var(--meac-dark);">
            Selecionados: <span id="chamada-contador">${presentesSet.size}</span> de ${elegiveis.length}
        </p>
        <div class="check-grid" id="chamada-lista" style="max-height:290px;"></div>
        <p id="chamada-erro" class="erro"></p>
        <div class="modal-actions">
            <button type="button" class="btn btn-outline" onclick="closeModal()">Cancelar</button>
            <button type="button" class="btn btn-success" id="btn-salvar-chamada">Salvar presença</button>
        </div>
    `);

    function renderListaChamada() {
        const termo = document.getElementById('chamada-busca').value.trim().toLowerCase();
        const visiveis = elegiveis.filter((i) => i.nome.toLowerCase().includes(termo));
        const box = document.getElementById('chamada-lista');

        if (visiveis.length === 0) {
            box.innerHTML = '<div class="empty-state" style="grid-column:1/-1">Nenhum integrante elegível encontrado.</div>';
            return;
        }

        box.innerHTML = visiveis.map((i) => `
            <label class="check-item">
                <input type="checkbox" class="cb-presenca" value="${i.id}" ${presentesSet.has(i.id) ? 'checked' : ''}>
                <span>${esc(i.nome)}</span>
            </label>
        `).join('');

        box.querySelectorAll('.cb-presenca').forEach((cb) => {
            cb.addEventListener('change', () => {
                const iid = Number(cb.value);
                if (cb.checked) presentesSet.add(iid);
                else presentesSet.delete(iid);
                document.getElementById('chamada-contador').textContent = presentesSet.size;
            });
        });
    }

    document.getElementById('chamada-busca').addEventListener('input', renderListaChamada);
    document.getElementById('btn-marcar-todos').addEventListener('click', () => {
        elegiveis.forEach((i) => presentesSet.add(i.id));
        document.getElementById('chamada-contador').textContent = presentesSet.size;
        renderListaChamada();
    });
    document.getElementById('btn-desmarcar-todos').addEventListener('click', () => {
        presentesSet.clear();
        document.getElementById('chamada-contador').textContent = 0;
        renderListaChamada();
    });

    document.getElementById('btn-salvar-chamada').addEventListener('click', async () => {
        const erroEl = document.getElementById('chamada-erro');
        erroEl.textContent = '';
        try {
            await Api.request(`/api/eventos/${evento.id}/`, {
                method: 'PATCH',
                body: { presentes: Array.from(presentesSet) },
            });
            showToast('Chamada salva com sucesso!', 'success');
            closeModal();
            await carregarTudo();
        } catch (err) {
            erroEl.textContent = err.message;
        }
    });

    renderListaChamada();
}

async function excluirEvento(id) {
    if (!confirm('Deseja excluir este evento e sua lista de presença?')) return;
    try {
        await Api.request(`/api/eventos/${id}/`, { method: 'DELETE' });
        showToast('Evento excluído.', 'success');
        await carregarTudo();
    } catch (err) {
        showToast(err.message, 'error');
    }
}

// ---------- ABAS PERSONALIZADAS (BASE) ----------

function urlSegura(url) {
    return /^https?:\/\//i.test((url || '').trim());
}

function renderSidebarAbas() {
    const btnNova = document.getElementById('btn-nova-aba');
    btnNova.classList.toggle('oculto', !podeGerenciarAbas());

    const container = document.getElementById('dynamic-nav-items');
    const divider = document.getElementById('dynamic-nav-divider');
    const visiveis = state.abas.filter((a) => a.ativa || podeGerenciarAbas());

    divider.classList.toggle('oculto', visiveis.length === 0);

    container.innerHTML = visiveis.map((aba) => {
        const viewKey = `custom-${aba.id}`;
        const ativa = state.view === viewKey ? 'active' : '';
        const sufixoInativa = aba.ativa ? '' : ' <small style="opacity:.6">(oculta)</small>';
        return `
            <button class="nav-item ${ativa}" data-view="${viewKey}">
                <span class="nav-dot" style="background:${esc(aba.cor || '#0077b6')}"></span>
                <span>${esc(aba.nome)}${sufixoInativa}</span>
            </button>`;
    }).join('');

    container.querySelectorAll('.nav-item').forEach((btn) => {
        btn.addEventListener('click', () => mudarView(btn.dataset.view));
    });
}

function badgesAcessoAba(aba) {
    const badges = [];
    if (aba.acesso_publico) {
        badges.push('<span class="badge badge-green">Todos os usuários logados</span>');
    } else if (aba.somente_diretoria) {
        badges.push('<span class="badge badge-red">Somente Diretoria</span>');
    } else {
        (aba.cargos_permitidos || []).forEach((cargo) => {
            badges.push(`<span class="badge badge-purple">${esc(LABELS_CARGO[cargo] || cargo)}</span>`);
        });
        (aba.setores_permitidos || []).forEach((sid) => {
            badges.push(badgeSetor(sid));
        });
    }
    return badges.join('') || '<span class="badge badge-gray">Sem regra definida</span>';
}

function renderAbaPersonalizada(abaId) {
    const sec = document.getElementById('view-custom');
    const aba = state.abas.find((a) => a.id === abaId);

    if (!aba) {
        mudarView('dashboard');
        return;
    }

    const cfg = aba.configuracoes || {};
    const url = (cfg.url_externa || '').trim();
    const acoesDiretoria = podeGerenciarAbas()
        ? `
            <div style="display:flex;gap:0.5rem;flex-wrap:wrap;">
                <button class="btn btn-sm btn-outline" onclick="abrirModalNovaAba(${aba.id})">Configurar aba</button>
                <button class="btn btn-sm btn-danger-outline" onclick="excluirAba(${aba.id})">Excluir aba</button>
            </div>`
        : '';

    let corpoHtml = '';
    if (aba.tipo === 'LINK' && urlSegura(url)) {
        corpoHtml = `
            <div class="empty-state">
                <p style="margin-bottom:1rem;">Esta aba redireciona para um recurso externo:</p>
                <a class="btn btn-primary" href="${esc(url)}" target="_blank" rel="noopener noreferrer">
                    Abrir link externo
                </a>
            </div>`;
    } else {
        corpoHtml = `
            <div class="empty-state">
                Base da aba criada no tipo <strong>${esc(LABELS_TIPO_ABA[aba.tipo] || aba.tipo)}</strong>.<br>
                <small style="color:var(--text-muted)">Assim que as regras de conteúdo forem definidas, os módulos entram aqui.</small>
            </div>`;
    }

    sec.innerHTML = `
        <div class="card" style="border-top:4px solid ${esc(aba.cor || '#0077b6')}">
            <div class="card-header">
                <div>
                    <h2 style="display:flex;align-items:center;gap:0.55rem;">
                        <span class="nav-dot" style="width:12px;height:12px;background:${esc(aba.cor || '#0077b6')}"></span>
                        ${esc(aba.nome)}
                        ${aba.ativa ? '' : '<span class="badge badge-gray">Oculta</span>'}
                    </h2>
                    ${aba.descricao ? `<p style="margin:0.4rem 0 0;color:var(--text-muted);">${esc(aba.descricao)}</p>` : ''}
                </div>
                ${acoesDiretoria}
            </div>

            <div class="config-section">
                <div class="config-section-title">Quem pode acessar</div>
                <div class="entity-meta" style="margin-top:0;">${badgesAcessoAba(aba)}</div>
                <div style="margin-top:0.65rem;font-size:0.84rem;color:var(--text-muted);">
                    Tipo: <strong>${esc(LABELS_TIPO_ABA[aba.tipo] || aba.tipo)}</strong> ·
                    Edição pelos membros autorizados: <strong>${cfg.permite_editar ? 'Permitida' : 'Apenas leitura'}</strong>
                </div>
            </div>

            <div style="padding-top:0.5rem;">${corpoHtml}</div>
        </div>
    `;
}

function abrirModalNovaAba(id = null) {
    const item = id ? state.abas.find((a) => a.id === id) : null;
    const cfg = item?.configuracoes || {};
    const corAtual = item?.cor || '#0077b6';
    const cargosMarcados = new Set(item?.cargos_permitidos || []);
    const setoresMarcados = new Set(item?.setores_permitidos || []);

    const swatchesHtml = CORES_ABA_MEAC.map((c) => `
        <button type="button"
                class="color-swatch ${corAtual === c.hex ? 'selected' : ''}"
                data-cor="${c.hex}"
                title="${c.nome}"
                style="background:${c.hex}"></button>
    `).join('');

    openModal(item ? `Configurar Aba — ${item.nome}` : 'Nova Aba Personalizada', `
        <form id="form-aba">
            <div class="config-section">
                <div class="config-section-title">1. Identidade da aba</div>
                <div class="form-row">
                    <div class="form-group">
                        <label class="field-label" for="aba-nome">Nome da aba *</label>
                        <input type="text" id="aba-nome" required maxlength="60" placeholder="Ex.: Escala de Som, Anjos..." value="${esc(item?.nome || '')}">
                    </div>
                    <div class="form-group">
                        <label class="field-label" for="aba-tipo">Tipo</label>
                        <select id="aba-tipo">
                            <option value="CONTEUDO" ${!item || item.tipo === 'CONTEUDO' ? 'selected' : ''}>Painel / Conteúdo livre</option>
                            <option value="LISTA" ${item?.tipo === 'LISTA' ? 'selected' : ''}>Lista / Checklist de demandas</option>
                            <option value="LINK" ${item?.tipo === 'LINK' ? 'selected' : ''}>Link externo</option>
                        </select>
                    </div>
                </div>
                <div class="form-group">
                    <label class="field-label" for="aba-descricao">Descrição / finalidade</label>
                    <textarea id="aba-descricao" style="min-height:70px;" placeholder="Para que serve esta aba?">${esc(item?.descricao || '')}</textarea>
                </div>
                <div class="form-group" style="margin-bottom:0;">
                    <label class="field-label">Cor na barra lateral</label>
                    <input type="hidden" id="aba-cor" value="${esc(corAtual)}">
                    <div class="color-swatch-row" id="aba-cor-swatches">${swatchesHtml}</div>
                </div>
            </div>

            <div class="config-section">
                <div class="config-section-title">2. Quem pode acessar esta aba?</div>
                <div style="display:flex;flex-wrap:wrap;gap:0.65rem;margin-bottom:0.85rem;">
                    <label class="check-item">
                        <input type="checkbox" id="aba-publica" ${item?.acesso_publico ? 'checked' : ''}>
                        <span>Todos os usuários logados</span>
                    </label>
                    <label class="check-item">
                        <input type="checkbox" id="aba-somente-diretoria" ${item?.somente_diretoria ? 'checked' : ''}>
                        <span>Somente Diretoria</span>
                    </label>
                </div>

                <div id="aba-regras-detalhe">
                    <div class="form-group">
                        <label class="field-label">Cargos permitidos</label>
                        <div class="check-grid" style="max-height:none;">
                            <label class="check-item">
                                <input type="checkbox" name="aba-cargo" value="COORDENADOR" ${cargosMarcados.has('COORDENADOR') ? 'checked' : ''}>
                                <span>Coordenador</span>
                            </label>
                            <label class="check-item">
                                <input type="checkbox" name="aba-cargo" value="TRABALHADOR" ${cargosMarcados.has('TRABALHADOR') ? 'checked' : ''}>
                                <span>Trabalhador</span>
                            </label>
                        </div>
                    </div>
                    <div class="form-group" style="margin-bottom:0;">
                        <label class="field-label">Setores permitidos</label>
                        <div class="check-grid">
                            ${state.setores.map((s) => `
                                <label class="check-item">
                                    <input type="checkbox" name="aba-setor" value="${s.id}" ${setoresMarcados.has(s.id) ? 'checked' : ''}>
                                    <span>${esc(s.nome)}</span>
                                </label>
                            `).join('') || '<span style="color:var(--text-muted)">Nenhum setor cadastrado.</span>'}
                        </div>
                    </div>
                </div>
            </div>

            <div class="config-section" style="margin-bottom:0.5rem;">
                <div class="config-section-title">3. Configurações extras</div>
                <div id="aba-campo-link" class="form-group oculto">
                    <label class="field-label" for="aba-url">URL externa</label>
                    <input type="text" id="aba-url" placeholder="https://..." value="${esc(cfg.url_externa || '')}">
                </div>
                <div class="form-row">
                    <div class="form-group" style="margin-bottom:0;">
                        <label class="field-label" for="aba-ordem">Ordem no menu</label>
                        <input type="number" id="aba-ordem" min="0" value="${item ? item.ordem : state.abas.length}">
                    </div>
                    <div class="form-group" style="margin-bottom:0;display:flex;flex-direction:column;gap:0.4rem;justify-content:flex-end;">
                        <label class="check-item">
                            <input type="checkbox" id="aba-permite-editar" ${cfg.permite_editar ? 'checked' : ''}>
                            <span>Quem acessa pode editar</span>
                        </label>
                        <label class="check-item">
                            <input type="checkbox" id="aba-ativa" ${!item || item.ativa ? 'checked' : ''}>
                            <span>Aba visível no menu</span>
                        </label>
                    </div>
                </div>
            </div>

            <p id="form-aba-erro" class="erro"></p>
            <div class="modal-actions">
                <button type="button" class="btn btn-outline" onclick="closeModal()">Cancelar</button>
                <button type="submit" class="btn btn-primary">${item ? 'Salvar configurações' : 'Criar aba'}</button>
            </div>
        </form>
    `);

    document.querySelectorAll('#aba-cor-swatches .color-swatch').forEach((btn) => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('#aba-cor-swatches .color-swatch').forEach((b) => b.classList.remove('selected'));
            btn.classList.add('selected');
            document.getElementById('aba-cor').value = btn.dataset.cor;
        });
    });

    const cbPublica = document.getElementById('aba-publica');
    const cbDiretoria = document.getElementById('aba-somente-diretoria');
    const blocoRegras = document.getElementById('aba-regras-detalhe');
    const selTipo = document.getElementById('aba-tipo');
    const campoLink = document.getElementById('aba-campo-link');

    function atualizarVisibilidadeRegras() {
        const travar = cbPublica.checked || cbDiretoria.checked;
        blocoRegras.classList.toggle('oculto', travar);
    }

    cbPublica.addEventListener('change', () => {
        if (cbPublica.checked) cbDiretoria.checked = false;
        atualizarVisibilidadeRegras();
    });
    cbDiretoria.addEventListener('change', () => {
        if (cbDiretoria.checked) cbPublica.checked = false;
        atualizarVisibilidadeRegras();
    });
    selTipo.addEventListener('change', () => {
        campoLink.classList.toggle('oculto', selTipo.value !== 'LINK');
    });

    atualizarVisibilidadeRegras();
    campoLink.classList.toggle('oculto', selTipo.value !== 'LINK');

    document.getElementById('form-aba').addEventListener('submit', async (e) => {
        e.preventDefault();
        const erroEl = document.getElementById('form-aba-erro');
        erroEl.textContent = '';

        const publica = cbPublica.checked;
        const soDiretoria = cbDiretoria.checked;
        const cargos = (publica || soDiretoria)
            ? []
            : Array.from(document.querySelectorAll('input[name="aba-cargo"]:checked')).map((el) => el.value);
        const setores = (publica || soDiretoria)
            ? []
            : Array.from(document.querySelectorAll('input[name="aba-setor"]:checked')).map((el) => Number(el.value));

        const configuracoes = {
            ...cfg,
            permite_editar: document.getElementById('aba-permite-editar').checked,
        };
        if (selTipo.value === 'LINK') {
            configuracoes.url_externa = document.getElementById('aba-url').value.trim();
        } else {
            delete configuracoes.url_externa;
        }

        const payload = {
            nome: document.getElementById('aba-nome').value.trim(),
            descricao: document.getElementById('aba-descricao').value.trim(),
            cor: document.getElementById('aba-cor').value,
            tipo: selTipo.value,
            ordem: Number(document.getElementById('aba-ordem').value) || 0,
            ativa: document.getElementById('aba-ativa').checked,
            acesso_publico: publica,
            somente_diretoria: soDiretoria,
            cargos_permitidos: cargos,
            setores_permitidos: setores,
            configuracoes,
        };

        try {
            let salva;
            if (item) {
                salva = await Api.request(`/api/abas/${item.id}/`, { method: 'PATCH', body: payload });
                showToast('Configurações da aba salvas!', 'success');
            } else {
                salva = await Api.request('/api/abas/', { method: 'POST', body: payload });
                showToast('Nova aba criada!', 'success');
            }
            closeModal();
            await carregarTudo();
            mudarView(`custom-${salva.id}`);
        } catch (err) {
            erroEl.textContent = err.message;
        }
    });
}

async function excluirAba(id) {
    const item = state.abas.find((a) => a.id === id);
    if (!confirm(`Deseja excluir a aba "${item?.nome}"?`)) return;
    try {
        await Api.request(`/api/abas/${id}/`, { method: 'DELETE' });
        showToast('Aba excluída.', 'success');
        if (state.view === `custom-${id}`) {
            mudarView('dashboard');
        }
        await carregarTudo();
    } catch (err) {
        showToast(err.message, 'error');
    }
}

// ---------- INICIALIZAÇÃO ----------

document.addEventListener('DOMContentLoaded', () => {
    Api.onUnauthorized = () => {
        showToast('Sua sessão expirou. Entre novamente.', 'info');
        atualizarSessao();
    };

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

    document.getElementById('btn-novo-integrante').addEventListener('click', () => abrirModalIntegrante());
    document.getElementById('btn-novo-setor').addEventListener('click', () => abrirModalSetor());
    document.getElementById('btn-nova-atividade').addEventListener('click', () => abrirModalAtividade());
    document.getElementById('btn-novo-evento').addEventListener('click', () => abrirModalEvento());
    document.getElementById('btn-nova-aba').addEventListener('click', () => abrirModalNovaAba());

    atualizarSessao();
});