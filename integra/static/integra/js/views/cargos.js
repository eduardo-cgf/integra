function renderCargos() {
    const grid = document.getElementById('grid-cargos');
    if (state.cargos.length === 0) {
        grid.innerHTML = '<div class="empty-state" style="grid-column:1/-1">Nenhum cargo cadastrado.</div>';
        return;
    }

    const rAdmin = rotulo('admin_label');
    const rAtivs = rotulo('atividades').toLowerCase();

    grid.innerHTML = state.cargos.map((c, idx) => {
        const qtdVinculos = state.integrantes.reduce((total, i) =>
            total + (i.vinculos_setor || []).filter((v) => Number(v.cargo) === c.id).length,
            0
        );

        const perms = [];
        if (c.is_admin_geral) perms.push(`<span class="badge badge-red">${esc(rAdmin)} geral</span>`);
        if (c.pode_gerenciar_atividades) perms.push(`<span class="badge badge-purple">Gerencia ${esc(rAtivs)}</span>`);
        if (c.pode_gerenciar_abas) perms.push('<span class="badge badge-blue">Gerencia abas</span>');
        if (c.pode_gerenciar_usuarios) perms.push('<span class="badge badge-orange">Gerencia usuários</span>');
        if (!perms.length) perms.push('<span class="badge badge-gray">Acesso padrão</span>');

        return `
            <div class="entity-card" style="border-top-color:${getCorBorda(idx)}">
                <div>
                    <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;">
                        <h3 style="margin:0;">${esc(c.nome)}</h3>
                        <span class="badge badge-gray">Ordem ${c.ordem}</span>
                    </div>
                    <p style="margin-top:0.4rem;">${esc(c.descricao || 'Sem descrição.')}</p>
                    <div class="entity-meta">${perms.join('')}</div>
                    <div style="margin-top:0.55rem;font-size:0.82rem;color:var(--text-muted);">
                        ${qtdVinculos} vínculo(s) ativo(s)
                    </div>
                </div>
                <div class="entity-actions">
                    <button class="btn btn-sm btn-outline" onclick="abrirModalCargo(${c.id})">Editar</button>
                    <button class="btn btn-sm btn-danger-outline" onclick="excluirCargo(${c.id})">Excluir</button>
                </div>
            </div>`;
    }).join('');
}

function abrirModalCargo(id = null) {
    const item = id ? state.cargos.find((c) => c.id === id) : null;
    const rAdmin = rotulo('admin_label');
    const rAtivs = rotulo('atividades').toLowerCase();
    const rSets = rotulo('setores').toLowerCase();

    openModal(item ? `Editar Cargo — ${item.nome}` : 'Novo Cargo', `
        <form id="form-cargo">
            <div class="form-row">
                <div class="form-group">
                    <label class="field-label" for="cargo-nome">Nome do cargo *</label>
                    <input type="text" id="cargo-nome" required maxlength="60" placeholder="Ex.: Coordenador, Líder..." value="${esc(item?.nome || '')}">
                </div>
                <div class="form-group">
                    <label class="field-label" for="cargo-ordem">Ordem de exibição</label>
                    <input type="number" id="cargo-ordem" min="0" value="${item ? item.ordem : state.cargos.length + 1}">
                </div>
            </div>
            <div class="form-group">
                <label class="field-label" for="cargo-descricao">Descrição</label>
                <textarea id="cargo-descricao" style="min-height:70px;">${esc(item?.descricao || '')}</textarea>
            </div>
            <div class="config-section" style="margin-bottom:0.5rem;">
                <div class="config-section-title">Permissões deste cargo</div>
                <div style="display:flex;flex-direction:column;gap:0.5rem;">
                    <label class="check-item">
                        <input type="checkbox" id="cargo-admin" ${item?.is_admin_geral ? 'checked' : ''}>
                        <span><strong>${esc(rAdmin)} geral</strong> — acesso administrativo total à organização</span>
                    </label>
                    <label class="check-item">
                        <input type="checkbox" id="cargo-ativ" ${item?.pode_gerenciar_atividades ? 'checked' : ''}>
                        <span>Gerenciar ${esc(rAtivs)} dos ${esc(rSets)} vinculados</span>
                    </label>
                    <label class="check-item">
                        <input type="checkbox" id="cargo-abas" ${item?.pode_gerenciar_abas ? 'checked' : ''}>
                        <span>Criar e gerenciar abas personalizadas</span>
                    </label>
                    <label class="check-item">
                        <input type="checkbox" id="cargo-usuarios" ${item?.pode_gerenciar_usuarios ? 'checked' : ''}>
                        <span>Gerenciar usuários e logins da organização</span>
                    </label>
                </div>
            </div>
            <p id="form-cargo-erro" class="erro"></p>
            <div class="modal-actions">
                <button type="button" class="btn btn-outline" onclick="closeModal()">Cancelar</button>
                <button type="submit" class="btn btn-primary">${item ? 'Salvar alterações' : 'Criar cargo'}</button>
            </div>
        </form>
    `);

    document.getElementById('form-cargo').addEventListener('submit', async (e) => {
        e.preventDefault();
        const erroEl = document.getElementById('form-cargo-erro');
        erroEl.textContent = '';

        const payload = {
            nome: document.getElementById('cargo-nome').value.trim(),
            ordem: Number(document.getElementById('cargo-ordem').value) || 0,
            descricao: document.getElementById('cargo-descricao').value.trim(),
            is_admin_geral: document.getElementById('cargo-admin').checked,
            pode_gerenciar_atividades: document.getElementById('cargo-ativ').checked,
            pode_gerenciar_abas: document.getElementById('cargo-abas').checked,
            pode_gerenciar_usuarios: document.getElementById('cargo-usuarios').checked,
        };

        await comBotaoOcupado(e.submitter, async () => {
            try {
                if (item) {
                    await Api.request(`/api/cargos/${item.id}/`, { method: 'PATCH', body: payload });
                    showToast('Cargo atualizado!', 'success');
                } else {
                    await Api.request('/api/cargos/', { method: 'POST', body: payload });
                    showToast('Cargo criado!', 'success');
                }
                closeModal();
                await carregarTudo();
            } catch (err) {
                erroEl.textContent = err.message;
            }
        });
    });
}

async function excluirCargo(id) {
    const item = state.cargos.find((c) => c.id === id);
    if (!await confirmar(`Excluir o cargo "${item?.nome}"?`)) return;
    try {
        await Api.request(`/api/cargos/${id}/`, { method: 'DELETE' });
        showToast('Cargo excluído.', 'success');
        await carregarTudo();
    } catch (err) {
        showToast(err.message, 'error');
    }
}