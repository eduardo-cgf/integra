const HEX_RE = /^#[0-9A-Fa-f]{6}$/;

const DEFAULT_PALETA = [
    { hex: '#0077b6', nome: 'Azul' },
    { hex: '#76b82a', nome: 'Verde' },
    { hex: '#ffc200', nome: 'Amarelo' },
    { hex: '#6b5ba6', nome: 'Roxo' },
    { hex: '#d61a1a', nome: 'Vermelho' },
    { hex: '#f27d0c', nome: 'Laranja' },
];

const DEFAULT_ROTULOS = {
    integrante: 'Integrante',
    integrantes: 'Integrantes',
    setor: 'Setor',
    setores: 'Setores',
    atividade: 'Atividade',
    atividades: 'Atividades',
    evento: 'Evento',
    eventos: 'Eventos & Chamada',
    anjo: 'Anjo',
    chamada: 'Chamada',
    painel_titulo: 'Painel da Organização',
    admin_label: 'Administração',
};

const DEFAULT_MODULOS = {
    anjo: false,
    aniversariantes: true,
    chamada: true,
    abas_personalizadas: true,
};

const LABELS_TIPO_ABA = {
    CONTEUDO: 'Painel / Conteúdo livre',
    LISTA: 'Lista / Checklist de demandas',
    LINK: 'Link externo',
};

const state = {
    view: 'dashboard',
    me: null,
    config: null,
    abaBusca: '',
    cargos: [],
    setores: [],
    atividades: [],
    integrantes: [],
    eventos: [],
    abas: [],
    usuarios: [],
};

// ---------- WHITE-LABEL (RÓTULOS, MÓDULOS, CORES) ----------

function rotulo(chave, fallback = '') {
    const val = state.config?.rotulos?.[chave];
    if (val && String(val).trim()) return String(val).trim();
    return DEFAULT_ROTULOS[chave] || fallback || chave;
}

function moduloAtivo(chave) {
    const modulos = state.config?.modulos_ativos;
    if (modulos && Object.prototype.hasOwnProperty.call(modulos, chave)) {
        return Boolean(modulos[chave]);
    }
    return Boolean(DEFAULT_MODULOS[chave]);
}

function getPaleta() {
    const lista = Array.isArray(state.config?.paleta_cores)
        ? state.config.paleta_cores.filter((c) => c && HEX_RE.test(String(c.hex || '')))
        : [];
    if (lista.length > 0) return lista;

    const prim = safeHex(state.config?.cor_primaria, '#0077b6');
    const sec = safeHex(state.config?.cor_secundaria, '#6b5ba6');
    const acc = safeHex(state.config?.cor_destaque, '#f27d0c');
    return [
        { hex: prim, nome: 'Primária' },
        { hex: sec, nome: 'Secundária' },
        { hex: acc, nome: 'Destaque' },
        ...DEFAULT_PALETA,
    ].filter((item, idx, arr) => arr.findIndex((x) => x.hex.toLowerCase() === item.hex.toLowerCase()) === idx);
}

function getCorBorda(index = 0) {
    const paleta = getPaleta();
    const pos = Math.abs(Number(index) || 0) % paleta.length;
    return paleta[pos].hex;
}

function getTituloView(viewName) {
    if (viewName === 'dashboard') return rotulo('painel_titulo');
    if (viewName === 'integrantes') return rotulo('integrantes');
    if (viewName === 'setores') return rotulo('setores');
    if (viewName === 'atividades') return rotulo('atividades');
    if (viewName === 'eventos') return rotulo('eventos');
    if (viewName === 'usuarios') return 'Usuários & Acessos';
    if (viewName === 'cargos') return 'Cargos & Permissões';
    if (viewName === 'configuracoes') return 'Configurações da Organização';
    return state.config?.nome_sistema || 'Integra';
}

function safeHex(cor, fallback = '#0077b6') {
    return HEX_RE.test(String(cor || '')) ? String(cor) : fallback;
}

function hexParaRgb(hex) {
    const limpo = safeHex(hex).slice(1);
    return {
        r: parseInt(limpo.slice(0, 2), 16),
        g: parseInt(limpo.slice(2, 4), 16),
        b: parseInt(limpo.slice(4, 6), 16),
    };
}

function hexComAlpha(hex, alpha = 0.14) {
    const { r, g, b } = hexParaRgb(hex);
    return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

function escurecerHex(hex, fator = 0.24) {
    const { r, g, b } = hexParaRgb(hex);
    const clamp = (n) => Math.max(0, Math.min(255, Math.round(n * (1 - fator))));
    const toHex = (n) => n.toString(16).padStart(2, '0');
    return `#${toHex(clamp(r))}${toHex(clamp(g))}${toHex(clamp(b))}`;
}

function corDoTexto(fundo) {
    const { r, g, b } = hexParaRgb(fundo);
    const [R, G, B] = [r, g, b].map((v) => {
        const c = v / 255;
        return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
    });
    const luz = 0.2126 * R + 0.7152 * G + 0.0722 * B; // luminância (WCAG)
    const comBranco = 1.05 / (luz + 0.05);
    const comEscuro = (luz + 0.05) / 0.06;
    return comBranco >= comEscuro ? '#ffffff' : '#1c1917';
}

function iniciais(nome) {
    const partes = String(nome || 'I').trim().split(/\s+/).filter(Boolean);
    if (!partes.length) return 'I';
    if (partes.length === 1) return partes[0].slice(0, 2).toUpperCase();
    return (partes[0][0] + partes[partes.length - 1][0]).toUpperCase();
}

function urlImagemSegura(url) {
    if (!url) return '';
    const s = String(url).trim();
    return (s.startsWith('/') || /^https?:\/\//i.test(s)) ? s : '';
}

function aplicarConfigVisual() {
    const cfg = state.config || {};
    const prim = safeHex(cfg.cor_primaria, '#0077b6');
    const sec = safeHex(cfg.cor_secundaria, '#6b5ba6');
    const acc = safeHex(cfg.cor_destaque, '#f27d0c');

    const root = document.documentElement.style;
    root.setProperty('--color-primary', prim);
    root.setProperty('--color-primary-dark', escurecerHex(prim, 0.20));
    root.setProperty('--color-primary-soft', hexComAlpha(prim, 0.10));
    root.setProperty('--color-primary-ring', hexComAlpha(prim, 0.15));
    root.setProperty('--color-secondary', sec);
    root.setProperty('--color-accent', acc);
    root.setProperty('--color-on-primary', corDoTexto(prim));

    // Faixa superior com paleta configurada ou trio principal
    const stripe = document.getElementById('brand-stripe');
    if (stripe) {
        const cores = (Array.isArray(cfg.paleta_cores) && cfg.paleta_cores.length >= 2)
            ? cfg.paleta_cores.map((c) => safeHex(c.hex, prim))
            : [prim, sec, acc];
        const passo = 100 / cores.length;
        const stops = cores.map((cor, idx) => `${cor} ${idx * passo}% ${(idx + 1) * passo}%`).join(', ');
        stripe.style.background = `linear-gradient(90deg, ${stops})`;
    }

    const nomeOrg = cfg.organizacao_nome || state.me?.organizacao?.nome || 'Organização';
    const nomeSistema = cfg.nome_sistema || 'Integra';
    const subtitulo = cfg.subtitulo || nomeOrg;
    const tagline = (cfg.tagline || '').trim();
    const logoUrl = urlImagemSegura(cfg.logo);
    const simboloUrl = urlImagemSegura(cfg.simbolo);

    document.title = `${nomeSistema} — ${nomeOrg}`;

    const faviconEl = document.getElementById('favicon-link');
    if (faviconEl && (simboloUrl || logoUrl)) {
        faviconEl.href = simboloUrl || logoUrl;
    }

    // Tela de login
    const loginLogo = document.getElementById('login-logo');
    const loginBadge = document.getElementById('login-badge');
    const loginOrgName = document.getElementById('login-org-name');
    const loginSubtitle = document.getElementById('login-subtitle');

    if (loginOrgName) loginOrgName.textContent = nomeOrg;
    if (loginSubtitle) {
        loginSubtitle.innerHTML = `Sistema <strong>${esc(nomeSistema)}</strong>${cfg.subtitulo ? ` — ${esc(cfg.subtitulo)}` : ''}`;
    }
    if (loginLogo && loginBadge) {
        const imgLogin = logoUrl || simboloUrl;
        if (imgLogin) {
            loginLogo.src = imgLogin;
            loginLogo.alt = nomeOrg;
            loginLogo.classList.remove('oculto');
            loginBadge.classList.add('oculto');
        } else {
            loginLogo.classList.add('oculto');
            loginBadge.textContent = iniciais(nomeOrg);
            loginBadge.classList.remove('oculto');
        }
    }

    // Sidebar
    const sbSimbolo = document.getElementById('sidebar-simbolo');
    const sbBadge = document.getElementById('sidebar-badge');
    const sbTitle = document.getElementById('sidebar-brand-title');
    const sbSub = document.getElementById('sidebar-brand-sub');
    const sbTagline = document.getElementById('sidebar-tagline');

    if (sbTitle) sbTitle.textContent = nomeSistema;
    if (sbSub) sbSub.textContent = subtitulo;
    if (sbSimbolo && sbBadge) {
        const imgSb = simboloUrl || logoUrl;
        if (imgSb) {
            sbSimbolo.src = imgSb;
            sbSimbolo.alt = nomeOrg;
            sbSimbolo.classList.remove('oculto');
            sbBadge.classList.add('oculto');
        } else {
            sbSimbolo.classList.add('oculto');
            sbBadge.textContent = iniciais(nomeOrg);
            sbBadge.classList.remove('oculto');
        }
    }
    if (sbTagline) {
        sbTagline.textContent = tagline;
        sbTagline.classList.toggle('oculto', !tagline);
    }

    // Hero do Dashboard
    const heroNome = document.getElementById('hero-org-nome');
    const heroDesc = document.getElementById('hero-descricao');
    const heroSym = document.getElementById('hero-symbol');
    if (heroNome) heroNome.textContent = nomeOrg;
    if (heroDesc) {
        heroDesc.textContent = cfg.descricao_inicio || 'Acompanhe pessoas, setores, atividades e eventos em um só lugar.';
    }
    if (heroSym) {
        const imgHero = simboloUrl || logoUrl;
        if (imgHero) {
            heroSym.src = imgHero;
            heroSym.alt = nomeOrg;
            heroSym.classList.remove('oculto');
        } else {
            heroSym.classList.add('oculto');
        }
    }
}

function aplicarRotulosUI() {
    const rInt = rotulo('integrante');
    const rInts = rotulo('integrantes');
    const rSet = rotulo('setor');
    const rSets = rotulo('setores');
    const rAtiv = rotulo('atividade');
    const rAtivs = rotulo('atividades');
    const rEv = rotulo('evento');
    const rEvs = rotulo('eventos');
    const rAdmin = rotulo('admin_label');

    document.getElementById('nav-label-integrantes').textContent = rInts;
    document.getElementById('nav-label-setores').textContent = rSets;
    document.getElementById('nav-label-atividades').textContent = rAtivs;
    document.getElementById('nav-label-eventos').textContent = rEvs;

    document.getElementById('stat-label-integrantes').textContent = rInts;
    document.getElementById('stat-label-setores').textContent = rSets;
    document.getElementById('stat-label-atividades').textContent = rAtivs;
    document.getElementById('stat-label-eventos').textContent = rEvs;

    document.getElementById('heading-integrantes').textContent = rInts;
    document.getElementById('btn-novo-integrante').textContent = `+ Novo ${rInt.toLowerCase()}`;

    document.getElementById('heading-setores').textContent = rSets;
    document.getElementById('btn-novo-setor').textContent = `+ Novo ${rSet.toLowerCase()}`;

    document.getElementById('heading-atividades').textContent = rAtivs;
    document.getElementById('btn-nova-atividade').textContent = `+ Nova ${rAtiv.toLowerCase()}`;

    document.getElementById('heading-eventos').textContent = rEvs;
    document.getElementById('btn-novo-evento').textContent = `+ Novo ${rEv.toLowerCase()}`;
    document.getElementById('heading-proximos-eventos').textContent = `Próximos ${rEvs.split('&')[0].trim()}`;

    document.getElementById('usuarios-info-box').innerHTML =
        `Apenas quem precisa operar o sistema precisa de um login. ` +
        `Para conceder permissões de <strong>${esc(rAdmin)}</strong> ou de gestão, vincule o usuário a um ` +
        `<strong>${esc(rInt)}</strong> e defina o ${esc(rSet.toLowerCase())}/cargo na aba <strong>${esc(rInts)}</strong>.`;

    if (!state.view.startsWith('custom-')) {
        document.getElementById('topbar-title').textContent = getTituloView(state.view);
    }
}

// ---------- PERMISSÕES ----------

function isAdmin() {
    return Boolean(state.me?.is_admin);
}

function isDiretoria() {
    return isAdmin();
}

function podeGerenciarAtividades() {
    return Boolean(state.me?.pode_gerenciar_atividades);
}

function podeGerenciarAbas() {
    return Boolean(state.me?.pode_gerenciar_abas);
}

function podeGerenciarUsuarios() {
    return Boolean(state.me?.pode_gerenciar_usuarios);
}

function setoresGerenciaAtividadesIds() {
    return state.me?.setores_gerencia_atividades || [];
}

function podeEditarAtividade(atividade) {
    if (isAdmin()) return true;
    if (!podeGerenciarAtividades()) return false;
    const permitidos = setoresGerenciaAtividadesIds();
    return (atividade.setores || []).some((sid) => permitidos.includes(sid));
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

function estiloBadgePorHex(hex) {
    const cor = safeHex(hex, '#0077b6');
    return `background:${hexComAlpha(cor, 0.14)};color:${escurecerHex(cor, 0.28)};`;
}

function badgeSetor(setorId) {
    const setor = state.setores.find((s) => s.id === setorId);
    const nome = setor ? setor.nome : `${rotulo('setor')} #${setorId}`;
    const cor = getCorBorda(setorId);
    return `<span class="badge" style="${estiloBadgePorHex(cor)}">${esc(nome)}</span>`;
}

function badgeVinculo(vinculo) {
    const cor = getCorBorda(vinculo.setor);
    const cargoNome = vinculo.cargo_nome
        || state.cargos.find((c) => c.id === vinculo.cargo)?.nome
        || '';
    const sufixo = cargoNome ? ` · ${esc(cargoNome)}` : '';
    return `<span class="badge" style="${estiloBadgePorHex(cor)}">${esc(vinculo.setor_nome)}${sufixo}</span>`;
}

function showToast(msg, tipo = 'info') {
    const container = document.getElementById('toast-container');
    const el = document.createElement('div');
    el.className = `toast toast-${tipo}`;
    el.textContent = msg;
    container.appendChild(el);
    setTimeout(() => el.remove(), 4000);
}

let focoAnterior = null;

function openModal(titulo, html) {
    focoAnterior = document.activeElement;
    document.getElementById('modal-title').textContent = titulo;
    const corpo = document.getElementById('modal-body');
    corpo.innerHTML = html;
    document.getElementById('modal-backdrop').classList.remove('oculto');

    // liga cada label ao campo do mesmo grupo
    corpo.querySelectorAll('.form-group').forEach((grupo) => {
        const label = grupo.querySelector(':scope > label.field-label');
        const campo = grupo.querySelector(':scope > input:not([type="hidden"]), :scope > select, :scope > textarea');
        if (label && campo?.id) label.htmlFor = campo.id;
    });

    corpo.querySelector('input:not([type="hidden"]):not(:disabled), select:not(:disabled), textarea:not(:disabled)')?.focus();
}

function closeModal() {
    document.getElementById('modal-backdrop').classList.add('oculto');
    document.getElementById('modal-body').innerHTML = '';
    focoAnterior?.focus(); // devolve o foco para onde estava
}

function ativarTabelasResponsivas() {
    document.querySelectorAll('.table-wrap table').forEach((tabela) => {
        const tbody = tabela.tBodies[0];
        new MutationObserver(() => {
            const titulos = [...tabela.querySelectorAll('thead th')].map((th) => th.textContent.trim());
            tbody.querySelectorAll('td:not([colspan])').forEach((td) => {
                td.dataset.label = titulos[td.cellIndex] || '';
            });
        }).observe(tbody, { childList: true });
    });
}

function estadoVazio(texto, idBotao) {
    const botao = document.getElementById(idBotao);
    if (!botao || botao.classList.contains('oculto')) return esc(texto);
    return `${esc(texto)}<br><br>
        <button type="button" class="btn btn-sm btn-primary"
            onclick="document.getElementById('${idBotao}').click()">${esc(botao.textContent)}</button>`;
}

function confirmar(mensagem, textoBotao = 'Excluir') {
    return new Promise((resolve) => {
        const dialogo = document.createElement('dialog');
        dialogo.className = 'confirmacao';
        dialogo.innerHTML = `
            <form method="dialog">
                <p>${esc(mensagem)}</p>
                <div class="modal-actions">
                    <button class="btn btn-outline" value="nao" autofocus>Cancelar</button>
                    <button class="btn btn-danger-outline" value="sim">${esc(textoBotao)}</button>
                </div>
            </form>`;
        dialogo.addEventListener('close', () => {
            dialogo.remove();
            resolve(dialogo.returnValue === 'sim');
        });
        document.body.appendChild(dialogo);
        dialogo.showModal();
    });
}

async function comBotaoOcupado(botao, acao) {
    const texto = botao.textContent;
    botao.disabled = true;
    botao.textContent = 'Salvando...';
    try {
        await acao();
    } finally {
        botao.disabled = false;
        botao.textContent = texto;
    }
}