function renderSetores() {
    const grid = document.getElementById('grid-setores');
    if (state.setores.length === 0) {
        grid.innerHTML = '<div class="card empty-state">Nenhum setor cadastrado.</div>';
        return;
    }

    const ehDiretoria = isDiretoria();

    grid.innerHTML = state.setores.map((s) => {
        const qtdMembros = state.integrantes.filter((i) => (i.setores || []).includes(s.id)).length;
        const qtdCoords = state.integrantes.filter((i) =>
            (i.vinculos_setor || []).some((v) => v.setor === s.id && v.cargo === 'COORDENADOR')
        ).length;
        const qtdAtiv = state.atividades.filter((a) => (a.setores || []).includes(s.id)).length;
        const cor = MEAC_BORDERS[s.id % MEAC_BORDERS.length];
        const tagDir = s.is_diretoria ? ' <span class="badge badge-red">Diretoria / Admin</span>' : '';

        return `
            <div class="entity-card" style="border-top-color:${cor}">
                <div>
                    <h3>${esc(s.nome)}${tagDir}</h3>
                    <p>${esc(s.descricao || 'Sem descrição cadastrada.')}</p>
                    <div class="entity-meta">
                        <span class="badge badge-blue">${qtdMembros} integrante(s)</span>
                        <span class="badge badge-purple">${qtdCoords} coord.</span>
                        <span class="badge badge-green">${qtdAtiv} atividade(s)</span>
                    </div>
                </div>
                ${ehDiretoria ? `
                <div class="entity-actions">
                    <button class="btn btn-sm btn-outline" onclick="abrirModalSetor(${s.id})">Editar</button>
                    <button class="btn btn-sm btn-danger-outline" onclick="excluirSetor(${s.id})">Excluir</button>
                </div>` : ''}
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
            <div class="form-group">
                <label class="check-item">
                    <input type="checkbox" id="set-diretoria" ${item?.is_diretoria ? 'checked' : ''}>
                    <span>Setor de Diretoria (membros têm acesso administrativo a todo o sistema)</span>
                </label>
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
            is_diretoria: document.getElementById('set-diretoria').checked,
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