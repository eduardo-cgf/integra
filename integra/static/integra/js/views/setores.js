function renderSetores() {
    const grid = document.getElementById('grid-setores');
    const rSet = rotulo('setor');
    const rInts = rotulo('integrantes').toLowerCase();
    const rAtivs = rotulo('atividades').toLowerCase();
    const rAdmin = rotulo('admin_label');

    if (state.setores.length === 0) {
        grid.innerHTML = `<div class="card empty-state">${estadoVazio(`Ainda não há ${rotulo('setores').toLowerCase()}.`, 'btn-novo-setor')}</div>`;
        return;
    }

    const admin = isAdmin();
    const cargosGestaoIds = new Set(
        state.cargos
            .filter((c) => c.pode_gerenciar_atividades || c.pode_gerenciar_abas || c.is_admin_geral)
            .map((c) => c.id)
    );

    grid.innerHTML = state.setores.map((s) => {
        const qtdMembros = state.integrantes.filter((i) => (i.setores || []).includes(s.id)).length;
        const qtdGestores = state.integrantes.filter((i) =>
            (i.vinculos_setor || []).some((v) => v.setor === s.id && cargosGestaoIds.has(Number(v.cargo)))
        ).length;
        const qtdAtiv = state.atividades.filter((a) => (a.setores || []).includes(s.id)).length;
        const cor = getCorBorda(s.id);
        const tagDir = s.is_diretoria ? ` <span class="badge badge-red">${esc(rAdmin)}</span>` : '';

        return `
            <div class="entity-card" style="border-top-color:${cor}">
                <div>
                    <h3>${esc(s.nome)}${tagDir}</h3>
                    <p>${esc(s.descricao || 'Sem descrição cadastrada.')}</p>
                    <div class="entity-meta">
                        <span class="badge badge-blue">${qtdMembros} ${esc(rInts)}</span>
                        ${qtdGestores > 0 ? `<span class="badge badge-purple">${qtdGestores} gestão</span>` : ''}
                        <span class="badge badge-green">${qtdAtiv} ${esc(rAtivs)}</span>
                    </div>
                </div>
                ${admin ? `
                <div class="entity-actions">
                    <button class="btn btn-sm btn-outline" onclick="abrirModalSetor(${s.id})">Editar</button>
                    <button class="btn btn-sm btn-danger-outline" onclick="excluirSetor(${s.id})">Excluir</button>
                </div>` : ''}
            </div>`;
    }).join('');
}

function abrirModalSetor(id = null) {
    const item = id ? state.setores.find((s) => s.id === id) : null;
    const rSet = rotulo('setor');
    const rAdmin = rotulo('admin_label');

    openModal(item ? `Editar ${rSet}` : `Novo ${rSet}`, `
        <form id="form-setor">
            <div class="form-group">
                <label class="field-label">Nome *</label>
                <input type="text" id="set-nome" required value="${esc(item?.nome || '')}">
            </div>
            <div class="form-group">
                <label class="field-label">Descrição</label>
                <textarea id="set-descricao">${esc(item?.descricao || '')}</textarea>
            </div>
            <div class="form-group">
                <label class="check-item">
                    <input type="checkbox" id="set-diretoria" ${item?.is_diretoria ? 'checked' : ''}>
                    <span>${esc(rSet)} de ${esc(rAdmin)} (membros têm acesso administrativo total)</span>
                </label>
            </div>
            <p id="form-set-erro" class="erro"></p>
            <div class="modal-actions">
                <button type="button" class="btn btn-outline" onclick="closeModal()">Cancelar</button>
                <button type="submit" class="btn btn-primary">${item ? 'Salvar alterações' : `Criar ${esc(rSet.toLowerCase())}`}</button>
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
            is_diretoria: document.getElementById('set-diretoria').checked,
        };

        await comBotaoOcupado(e.submitter, async () => {
            try {
                if (item) {
                    await Api.request(`/api/setores/${item.id}/`, { method: 'PATCH', body: payload });
                    showToast(`${rSet} atualizado!`, 'success');
                } else {
                    await Api.request('/api/setores/', { method: 'POST', body: payload });
                    showToast(`${rSet} criado!`, 'success');
                }
                closeModal();
                await carregarTudo();
            } catch (err) {
                erroEl.textContent = err.message;
            }
        });
    });
}

async function excluirSetor(id) {
    const abertas = state.atividades.filter((a) => a.setores?.length === 1 && a.setores[0] === id).length;
    if (!await confirmar(`Excluir "${item?.nome}"? Os vínculos das pessoas serão removidos e ${abertas} atividade(s) ficarão abertas a todos.`)) return;
    try {
        await Api.request(`/api/setores/${id}/`, { method: 'DELETE' });
        showToast(`${rotulo('setor')} excluído.`, 'success');
        await carregarTudo();
    } catch (err) {
        showToast(err.message, 'error');
    }
}