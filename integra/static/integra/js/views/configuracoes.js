function renderConfiguracoes() {
    const container = document.getElementById('config-container');
    const cfg = state.config || {};
    const rot = { ...DEFAULT_ROTULOS, ...(cfg.rotulos || {}) };
    const mod = { ...DEFAULT_MODULOS, ...(cfg.modulos_ativos || {}) };
    const paletaAtual = (Array.isArray(cfg.paleta_cores) && cfg.paleta_cores.length > 0)
        ? cfg.paleta_cores.map((c) => ({ hex: safeHex(c.hex, '#0077b6'), nome: c.nome || '' }))
        : DEFAULT_PALETA.map((c) => ({ ...c }));

    const logoUrl = urlImagemSegura(cfg.logo);
    const simboloUrl = urlImagemSegura(cfg.simbolo);

    container.innerHTML = `
        <form id="form-config-org" class="card">
            <div class="card-header">
                <div>
                    <h2>Configurações da Organização</h2>
                    <small style="color:var(--text-muted)">
                        Endereço: <strong>/app/${esc(cfg.organizacao_slug || Api.getOrgSlug() || '')}/</strong>
                    </small>
                </div>
                <button type="submit" class="btn btn-primary">Salvar configurações</button>
            </div>

            <div class="config-section">
                <div class="config-section-title">1. Identidade &amp; Landing Page</div>
                <div class="form-row">
                    <div class="form-group">
                        <label class="field-label" for="orgcfg-nome">Nome da organização *</label>
                        <input type="text" id="orgcfg-nome" required value="${esc(cfg.organizacao_nome || '')}">
                    </div>
                    <div class="form-group">
                        <label class="field-label" for="orgcfg-sistema">Nome do sistema</label>
                        <input type="text" id="orgcfg-sistema" value="${esc(cfg.nome_sistema || 'Integra')}">
                    </div>
                </div>
                <div class="form-row">
                    <div class="form-group">
                        <label class="field-label" for="orgcfg-subtitulo">Subtítulo</label>
                        <input type="text" id="orgcfg-subtitulo" value="${esc(cfg.subtitulo || '')}">
                    </div>
                    <div class="form-group">
                        <label class="field-label" for="orgcfg-tagline">Tagline / frase curta</label>
                        <input type="text" id="orgcfg-tagline" value="${esc(cfg.tagline || '')}">
                    </div>
                </div>
                <div class="form-group">
                    <label class="field-label" for="orgcfg-descricao">Descrição do banner inicial</label>
                    <textarea id="orgcfg-descricao">${esc(cfg.descricao_inicio || '')}</textarea>
                </div>
                <label class="check-item" style="max-width:390px;">
                    <input type="checkbox" id="orgcfg-visivel" ${cfg.visivel_na_landing ? 'checked' : ''}>
                    <span>Exibir esta organização na vitrine da página inicial</span>
                </label>
            </div>

            <div class="config-section">
                <div class="config-section-title">2. Logótipo &amp; Símbolo</div>
                <div class="form-row">
                    <div class="form-group" style="margin-bottom:0;">
                        <label class="field-label" for="orgcfg-logo">Logo principal (tela de login)</label>
                        <div class="media-preview-box">
                            ${logoUrl
                                ? `<img src="${esc(logoUrl)}" class="media-preview-img" alt="Logo atual">
                                   <button type="button" class="btn btn-sm btn-danger-outline" id="btn-rm-logo">Remover</button>`
                                : '<span class="media-preview-empty">Nenhuma logo enviada.</span>'}
                        </div>
                        <input type="file" id="orgcfg-logo" accept="image/*">
                    </div>
                    <div class="form-group" style="margin-bottom:0;">
                        <label class="field-label" for="orgcfg-simbolo">Símbolo / ícone (menu, hero e favicon)</label>
                        <div class="media-preview-box">
                            ${simboloUrl
                                ? `<img src="${esc(simboloUrl)}" class="media-preview-img" alt="Símbolo atual">
                                   <button type="button" class="btn btn-sm btn-danger-outline" id="btn-rm-simbolo">Remover</button>`
                                : '<span class="media-preview-empty">Nenhum símbolo enviado.</span>'}
                        </div>
                        <input type="file" id="orgcfg-simbolo" accept="image/*">
                    </div>
                </div>
            </div>

            <div class="config-section">
                <div class="config-section-title">3. Cores &amp; Paleta</div>
                <div class="form-row-3 form-group">
                    <div>
                        <label class="field-label" for="orgcfg-cor1">Cor primária</label>
                        <input type="color" id="orgcfg-cor1" value="${safeHex(cfg.cor_primaria, '#0077b6')}">
                    </div>
                    <div>
                        <label class="field-label" for="orgcfg-cor2">Cor secundária</label>
                        <input type="color" id="orgcfg-cor2" value="${safeHex(cfg.cor_secundaria, '#6b5ba6')}">
                    </div>
                    <div>
                        <label class="field-label" for="orgcfg-cor3">Cor de destaque</label>
                        <input type="color" id="orgcfg-cor3" value="${safeHex(cfg.cor_destaque, '#f27d0c')}">
                    </div>
                </div>
                <label class="field-label">Paleta da faixa superior, badges e abas personalizadas</label>
                <div id="orgcfg-paleta-list" class="paleta-list"></div>
                <button type="button" id="btn-add-cor-paleta" class="btn btn-sm btn-outline">+ Adicionar cor</button>
            </div>

            <div class="config-section">
                <div class="config-section-title">4. Módulos ativos</div>
                <div class="check-grid" style="max-height:none;">
                    <label class="check-item">
                        <input type="checkbox" id="mod-anjo" ${mod.anjo ? 'checked' : ''}>
                        <span>Campo de ${esc(rot.anjo)}</span>
                    </label>
                    <label class="check-item">
                        <input type="checkbox" id="mod-aniversariantes" ${mod.aniversariantes ? 'checked' : ''}>
                        <span>Card de aniversariantes</span>
                    </label>
                    <label class="check-item">
                        <input type="checkbox" id="mod-chamada" ${mod.chamada ? 'checked' : ''}>
                        <span>${esc(rot.chamada)} / presença</span>
                    </label>
                    <label class="check-item">
                        <input type="checkbox" id="mod-abas" ${mod.abas_personalizadas ? 'checked' : ''}>
                        <span>Abas personalizadas</span>
                    </label>
                </div>
            </div>

            <div class="config-section" style="margin-bottom:0.5rem;">
                <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;margin-bottom:0.7rem;">
                    <div class="config-section-title" style="margin:0;">5. Vocabulário personalizado (rótulos)</div>
                    <button type="button" id="btn-reset-rotulos" class="btn btn-sm btn-outline">Restaurar padrão</button>
                </div>
                <div class="form-row-3">
                    <div class="form-group">
                        <label class="field-label" for="rot-painel_titulo">Título do painel</label>
                        <input type="text" id="rot-painel_titulo" value="${esc(rot.painel_titulo)}">
                    </div>
                    <div class="form-group">
                        <label class="field-label" for="rot-admin_label">Nome da administração</label>
                        <input type="text" id="rot-admin_label" value="${esc(rot.admin_label)}">
                    </div>
                    <div class="form-group">
                        <label class="field-label" for="rot-chamada">Nome da chamada/presença</label>
                        <input type="text" id="rot-chamada" value="${esc(rot.chamada)}">
                    </div>
                    <div class="form-group">
                        <label class="field-label" for="rot-integrante">Integrante (singular)</label>
                        <input type="text" id="rot-integrante" value="${esc(rot.integrante)}">
                    </div>
                    <div class="form-group">
                        <label class="field-label" for="rot-integrantes">Integrantes (plural)</label>
                        <input type="text" id="rot-integrantes" value="${esc(rot.integrantes)}">
                    </div>
                    <div class="form-group">
                        <label class="field-label" for="rot-anjo">Anjo / mentor</label>
                        <input type="text" id="rot-anjo" value="${esc(rot.anjo)}">
                    </div>
                    <div class="form-group">
                        <label class="field-label" for="rot-setor">Setor (singular)</label>
                        <input type="text" id="rot-setor" value="${esc(rot.setor)}">
                    </div>
                    <div class="form-group">
                        <label class="field-label" for="rot-setores">Setores (plural)</label>
                        <input type="text" id="rot-setores" value="${esc(rot.setores)}">
                    </div>
                    <div class="form-group">
                        <label class="field-label" for="rot-atividade">Atividade (singular)</label>
                        <input type="text" id="rot-atividade" value="${esc(rot.atividade)}">
                    </div>
                    <div class="form-group">
                        <label class="field-label" for="rot-atividades">Atividades (plural)</label>
                        <input type="text" id="rot-atividades" value="${esc(rot.atividades)}">
                    </div>
                    <div class="form-group">
                        <label class="field-label" for="rot-evento">Evento (singular)</label>
                        <input type="text" id="rot-evento" value="${esc(rot.evento)}">
                    </div>
                    <div class="form-group">
                        <label class="field-label" for="rot-eventos">Eventos (plural)</label>
                        <input type="text" id="rot-eventos" value="${esc(rot.eventos)}">
                    </div>
                </div>
            </div>

            <p id="form-cfg-erro" class="erro"></p>
            <div class="modal-actions">
                <button type="submit" class="btn btn-primary">Salvar configurações</button>
            </div>
        </form>
    `;

    const paletaList = document.getElementById('orgcfg-paleta-list');

    function adicionarLinhaPaleta(hex = '#0077b6', nome = '') {
        const row = document.createElement('div');
        row.className = 'paleta-row';
        row.innerHTML = `
            <input type="color" class="paleta-hex" value="${safeHex(hex, '#0077b6')}">
            <input type="text" class="paleta-nome" placeholder="Nome da cor" value="${esc(nome)}">
            <button type="button" class="btn btn-sm btn-danger-outline btn-rm-cor">Remover</button>
        `;
        row.querySelector('.btn-rm-cor').addEventListener('click', () => {
            if (paletaList.children.length <= 1) {
                showToast('Mantenha ao menos uma cor na paleta.', 'info');
                return;
            }
            row.remove();
        });
        paletaList.appendChild(row);
    }

    paletaAtual.forEach((c) => adicionarLinhaPaleta(c.hex, c.nome));

    document.getElementById('btn-add-cor-paleta').addEventListener('click', () => {
        adicionarLinhaPaleta('#0077b6', 'Nova cor');
    });

    document.getElementById('btn-reset-rotulos').addEventListener('click', () => {
        Object.entries(DEFAULT_ROTULOS).forEach(([chave, valor]) => {
            const el = document.getElementById(`rot-${chave}`);
            if (el) el.value = valor;
        });
        showToast('Rótulos padrão preenchidos. Clique em "Salvar configurações" para aplicar.', 'info');
    });

    const removerMidia = async (campo) => {
        if (!await confirmar(`Remover ${campo === 'logo' ? 'a logo' : 'o símbolo'} atual?`, 'Remover')) return;
        try {
            const updated = await Api.request('/api/config/', {
                method: 'PATCH',
                body: { [campo]: null },
            });
            state.config = updated;
            aplicarConfigVisual();
            renderConfiguracoes();
            showToast('Imagem removida.', 'success');
        } catch (err) {
            showToast(err.message, 'error');
        }
    };

    const btnRmLogo = document.getElementById('btn-rm-logo');
    if (btnRmLogo) btnRmLogo.addEventListener('click', () => removerMidia('logo'));
    const btnRmSimbolo = document.getElementById('btn-rm-simbolo');
    if (btnRmSimbolo) btnRmSimbolo.addEventListener('click', () => removerMidia('simbolo'));

    document.getElementById('form-config-org').addEventListener('submit', async (e) => {
        e.preventDefault();
        const erroEl = document.getElementById('form-cfg-erro');
        erroEl.textContent = '';

        const paleta_cores = Array.from(paletaList.querySelectorAll('.paleta-row')).map((row) => ({
            hex: row.querySelector('.paleta-hex').value,
            nome: row.querySelector('.paleta-nome').value.trim(),
        }));

        const rotulos = {};
        Object.keys(DEFAULT_ROTULOS).forEach((chave) => {
            rotulos[chave] = document.getElementById(`rot-${chave}`).value.trim() || DEFAULT_ROTULOS[chave];
        });

        const payload = {
            organizacao_nome: document.getElementById('orgcfg-nome').value.trim(),
            visivel_na_landing: document.getElementById('orgcfg-visivel').checked,
            nome_sistema: document.getElementById('orgcfg-sistema').value.trim() || 'Integra',
            subtitulo: document.getElementById('orgcfg-subtitulo').value.trim(),
            tagline: document.getElementById('orgcfg-tagline').value.trim(),
            descricao_inicio: document.getElementById('orgcfg-descricao').value.trim(),
            cor_primaria: document.getElementById('orgcfg-cor1').value,
            cor_secundaria: document.getElementById('orgcfg-cor2').value,
            cor_destaque: document.getElementById('orgcfg-cor3').value,
            paleta_cores,
            rotulos,
            modulos_ativos: {
                anjo: document.getElementById('mod-anjo').checked,
                aniversariantes: document.getElementById('mod-aniversariantes').checked,
                chamada: document.getElementById('mod-chamada').checked,
                abas_personalizadas: document.getElementById('mod-abas').checked,
            },
        };

        await comBotaoOcupado(e.submitter, async () => {
            try {
                let updated = await Api.request('/api/config/', {
                    method: 'PATCH',
                    body: payload,
                });

                const logoFile = document.getElementById('orgcfg-logo').files[0];
                const simboloFile = document.getElementById('orgcfg-simbolo').files[0];
                if (logoFile || simboloFile) {
                    const fd = new FormData();
                    if (logoFile) fd.append('logo', logoFile);
                    if (simboloFile) fd.append('simbolo', simboloFile);
                    updated = await Api.request('/api/config/', {
                        method: 'PATCH',
                        body: fd,
                    });
                }

                state.config = updated;
                if (state.me?.organizacao) {
                    state.me.organizacao.nome = updated.organizacao_nome;
                    state.me.organizacao.visivel_na_landing = updated.visivel_na_landing;
                }

                aplicarConfigVisual();
                aplicarRotulosUI();
                aplicarPermissoesUI();
                preencherFiltrosSelect();
                renderSidebarAbas();
                renderConfiguracoes();
                showToast('Configurações salvas!', 'success');
            } catch (err) {
                erroEl.textContent = err.message;
            }
        });
    });
}