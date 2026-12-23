const MEAC_BADGES = ['badge-blue', 'badge-green', 'badge-yellow', 'badge-purple', 'badge-red', 'badge-orange'];
const MEAC_BORDERS = ['#0077b6', '#76b82a', '#ffc200', '#6b5ba6', '#d61a1a', '#f27d0c'];

const TITLES = {
    dashboard: 'Painel da Mocidade',
    integrantes: 'Integrantes',
    setores: 'Setores',
    atividades: 'Atividades',
    eventos: 'Eventos & Chamada',
    usuarios: 'Usuários & Acessos',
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

const state = {
    view: 'dashboard',
    me: null,
    abaBusca: '',
    setores: [],
    atividades: [],
    integrantes: [],
    eventos: [],
    abas: [],
    usuarios: [],
};

// ---------- PERMISSÕES ----------

function isDiretoria() {
    return Boolean(state.me?.is_diretoria);
}

function isCoordenador() {
    return Boolean(state.me?.is_coordenador);
}

function podeGerenciarAbas() {
    return Boolean(state.me?.pode_gerenciar_abas);
}

function setoresCoordenadosIds() {
    return (state.me?.vinculos || [])
        .filter((v) => v.cargo === 'COORDENADOR')
        .map((v) => v.setor);
}

function podeEditarAtividade(atividade) {
    if (isDiretoria()) return true;
    const coord = setoresCoordenadosIds();
    return (atividade.setores || []).some((sid) => coord.includes(sid));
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

function urlSegura(url) {
    return /^https?:\/\//i.test((url || '').trim());
}

function badgeSetor(setorId) {
    const setor = state.setores.find((s) => s.id === setorId);
    const nome = setor ? setor.nome : `Setor #${setorId}`;
    const classe = MEAC_BADGES[setorId % MEAC_BADGES.length];
    return `<span class="badge ${classe}">${esc(nome)}</span>`;
}

function badgeVinculo(vinculo) {
    const classe = MEAC_BADGES[vinculo.setor % MEAC_BADGES.length];
    const sufixo = vinculo.cargo === 'COORDENADOR' ? ' · Coord.' : '';
    return `<span class="badge ${classe}">${esc(vinculo.setor_nome)}${sufixo}</span>`;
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