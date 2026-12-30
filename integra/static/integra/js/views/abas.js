function renderSidebarAbas() {
    const ativo = moduloAtivo('abas_personalizadas');
    const btnNova = document.getElementById('btn-nova-aba');
    const container = document.getElementById('dynamic-nav-items');
    const divider = document.getElementById('dynamic-nav-divider');
    const searchWrap = document.getElementById('dynamic-nav-search-wrap');

    btnNova.classList.toggle('oculto', !(ativo && podeGerenciarAbas()));

    if (!ativo) {
        divider.classList.add('oculto');
        searchWrap.classList.add('oculto');
        container.innerHTML = '';
        return;
    }

    const visiveis = state.abas.filter((a) => a.ativa || a.pode_editar);
    divider.classList.toggle('oculto', visiveis.length === 0);
    searchWrap.classList.toggle('oculto', visiveis.length === 0);

    const termo = (state.abaBusca || '').trim().toLowerCase();
    const filtradas = !termo
        ? visiveis
        : visiveis.filter((a) =>
            (a.nome || '').toLowerCase().includes(termo) ||
            (a.descricao || '').toLowerCase().includes(termo)
        );

    if (visiveis.length > 0 && filtradas.length === 0) {
        container.innerHTML = '<div class="sidebar-empty-search">Nenhuma aba encontrada.</div>';
        return;
    }

    container.innerHTML = filtradas.map((aba) => {
        const viewKey = `custom-${aba.id}`;
        const ativa = state.view === viewKey ? 'active' : '';
        const sufixoInativa = aba.ativa ? '' : ' <small style="opacity:.6">(oculta)</small>';
        return `
            <button class="nav-item ${ativa}" data-view="${viewKey}">
                <span class="nav-dot" style="background:${safeHex(aba.cor, '#0077b6')}"></span>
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
        badges.push('<span class="badge badge-green">Todos os usuários desta organização</span>');
    } else if (aba.somente_admin) {
        badges.push(`<span class="badge badge-red">Somente ${esc(rotulo('admin_label'))}</span>`);
    } else {
        (aba.cargos_permitidos || []).forEach((cid) => {
            const cargo = state.cargos.find((c) => c.id === Number(cid));
            badges.push(`<span class="badge badge-purple">${esc(cargo ? cargo.nome : `Cargo #${cid}`)}</span>`);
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
    const acoes = aba.pode_editar
        ? `
            <div style="display:flex;gap:0.5rem;flex-wrap:wrap;">
                <button class="btn btn-sm btn-outline" onclick="abrirModalNovaAba(${aba.id})">Configurar aba</button>
                <button class="btn btn-sm btn-danger-outline" onclick="excluirAba(${aba.id})">Excluir aba</button>
            </div>`
        : '';

    const corpoHtml = (aba.tipo === 'LINK' && urlSegura(url))
        ? `
            <div class="empty-state">
                <p style="margin-bottom:1rem;">Esta aba redireciona para um recurso externo:</p>
                <a class="btn btn-primary" href="${esc(url)}" target="_blank" rel="noopener noreferrer">
                    Abrir link externo
                </a>
            </div>`
        : `
            <div class="empty-state">
                Base da aba criada no tipo <strong>${esc(LABELS_TIPO_ABA[aba.tipo] || aba.tipo)}</strong>.<br>
                <small style="color:var(--text-muted)">Assim que os módulos internos forem definidos, eles entram aqui.</small>
            </div>`;

    const cor = safeHex(aba.cor, '#0077b6');
    sec.innerHTML = `
        <div class="card" style="border-top:4px solid ${cor}">
            <div class="card-header">
                <div>
                    <h2 style="display:flex;align-items:center;gap:0.55rem;">
                        <span class="nav-dot" style="width:12px;height:12px;background:${cor}"></span>
                        ${esc(aba.nome)}
                        ${aba.ativa ? '' : '<span class="badge badge-gray">Oculta</span>'}
                    </h2>
                    ${aba.descricao ? `<p style="margin:0.4rem 0 0;color:var(--text-muted);">${esc(aba.descricao)}</p>` : ''}
                </div>
                ${acoes}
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
    const admin = isAdmin();
    const item = id ? state.abas.find((a) => a.id === id) : null;
    const cfg = item?.configuracoes || {};
    const paleta = getPaleta();
    const corAtual = safeHex(item?.cor, paleta[0]?.hex || '#0077b6');
    const cargosMarcados = new Set((item?.cargos_permitidos || []).map(Number));
    const setoresMarcados = new Set((item?.setores_permitidos || []).map(Number));
    const rSet = rotulo('setor').toLowerCase();
    const rSets = rotulo('setores');
    const rAdmin = rotulo('admin_label');

    const swatchesHtml = paleta.map((c) => `
        <button type="button"
                class="color-swatch ${corAtual.toLowerCase() === c.hex.toLowerCase() ? 'selected' : ''}"
                data-cor="${c.hex}"
                title="${esc(c.nome || c.hex)}"
                style="background:${c.hex}"></button>
    `).join('');

    openModal(item ? `Configurar Aba — ${item.nome}` : 'Nova Aba Personalizada', `
        <form id="form-aba">
            <div class="config-section">
                <div class="config-section-title">1. Identidade da aba</div>
                <div class="form-row">
                    <div class="form-group">
                        <label class="field-label" for="aba-nome">Nome da aba *</label>
                        <input type="text" id="aba-nome" required maxlength="60" placeholder="Ex.: Escalas, Documentos..." value="${esc(item?.nome || '')}">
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
                    <div class="color-swatch-row" id="aba-cor-swatches">
                        ${swatchesHtml}
                        <input type="color" id="aba-cor-custom" value="${esc(corAtual)}" title="Escolher outra cor" style="width:42px;height:30px;padding:1px;">
                    </div>
                </div>
            </div>

            <div class="config-section">
                <div class="config-section-title">2. Quem pode acessar esta aba?</div>
                <div style="display:flex;flex-wrap:wrap;gap:0.65rem;margin-bottom:0.85rem;">
                    <label class="check-item">
                        <input type="checkbox" id="aba-publica" ${item?.acesso_publico ? 'checked' : ''}>
                        <span>Todos os usuários desta organização</span>
                    </label>
                    <label class="check-item ${admin ? '' : 'oculto'}">
                        <input type="checkbox" id="aba-somente-admin" ${admin && item?.somente_admin ? 'checked' : ''} ${admin ? '' : 'disabled'}>
                        <span>Somente ${esc(rAdmin)}</span>
                    </label>
                </div>

                <div id="aba-regras-detalhe">
                    <p style="margin:0 0 0.7rem;font-size:0.82rem;color:var(--text-muted);">
                        Se marcar <strong>cargo(s) e ${esc(rSet)}(es)</strong> juntos, entra apenas quem tiver aquele cargo naquele ${esc(rSet)}.
                    </p>
                    <div class="form-group">
                        <label class="field-label">Cargos permitidos</label>
                        <div class="check-grid" style="max-height:140px;">
                            ${state.cargos.map((c) => `
                                <label class="check-item">
                                    <input type="checkbox" name="aba-cargo" value="${c.id}" ${cargosMarcados.has(c.id) ? 'checked' : ''}>
                                    <span>${esc(c.nome)}</span>
                                </label>
                            `).join('') || '<span style="color:var(--text-muted)">Nenhum cargo cadastrado.</span>'}
                        </div>
                    </div>
                    <div class="form-group" style="margin-bottom:0;">
                        <label class="field-label">${esc(rSets)} permitidos</label>
                        <div class="check-grid">
                            ${state.setores.map((s) => `
                                <label class="check-item">
                                    <input type="checkbox" name="aba-setor" value="${s.id}" ${setoresMarcados.has(s.id) ? 'checked' : ''}>
                                    <span>${esc(s.nome)}</span>
                                </label>
                            `).join('') || `<span style="color:var(--text-muted)">Nenhum ${esc(rSet)} cadastrado.</span>`}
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

    const hiddenCor = document.getElementById('aba-cor');
    const customCor = document.getElementById('aba-cor-custom');

    document.querySelectorAll('#aba-cor-swatches .color-swatch').forEach((btn) => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('#aba-cor-swatches .color-swatch').forEach((b) => b.classList.remove('selected'));
            btn.classList.add('selected');
            hiddenCor.value = btn.dataset.cor;
            customCor.value = btn.dataset.cor;
        });
    });

    customCor.addEventListener('input', () => {
        document.querySelectorAll('#aba-cor-swatches .color-swatch').forEach((b) => b.classList.remove('selected'));
        hiddenCor.value = customCor.value;
    });

    const cbPublica = document.getElementById('aba-publica');
    const cbAdmin = document.getElementById('aba-somente-admin');
    const blocoRegras = document.getElementById('aba-regras-detalhe');
    const selTipo = document.getElementById('aba-tipo');
    const campoLink = document.getElementById('aba-campo-link');

    function atualizarVisibilidadeRegras() {
        blocoRegras.classList.toggle('oculto', cbPublica.checked || cbAdmin.checked);
    }

    cbPublica.addEventListener('change', () => {
        if (cbPublica.checked) cbAdmin.checked = false;
        atualizarVisibilidadeRegras();
    });
    cbAdmin.addEventListener('change', () => {
        if (cbAdmin.checked) cbPublica.checked = false;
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
        const soAdmin = admin && cbAdmin.checked;
        const cargos = (publica || soAdmin)
            ? []
            : Array.from(document.querySelectorAll('input[name="aba-cargo"]:checked')).map((el) => Number(el.value));
        const setores = (publica || soAdmin)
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
            cor: hiddenCor.value,
            tipo: selTipo.value,
            ordem: Number(document.getElementById('aba-ordem').value) || 0,
            ativa: document.getElementById('aba-ativa').checked,
            acesso_publico: publica,
            somente_admin: soAdmin,
            cargos_permitidos: cargos,
            setores_permitidos: setores,
            configuracoes,
        };

        await comBotaoOcupado(e.submitter, async () => {
            try {
                const salva = item
                    ? await Api.request(`/api/abas/${item.id}/`, { method: 'PATCH', body: payload })
                    : await Api.request('/api/abas/', { method: 'POST', body: payload });
                showToast(item ? 'Configurações da aba salvas!' : 'Nova aba criada!', 'success');
                closeModal();
                await carregarTudo();
                mudarView(`custom-${salva.id}`);
            } catch (err) {
                erroEl.textContent = err.message;
            }
        });
    });
}

async function excluirAba(id) {
    const item = state.abas.find((a) => a.id === id);
    if (!await confirmar(`Excluir a aba "${item?.nome}"?`)) return;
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