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
        const podeEditar = podeEditarAtividade(a);

        return `
            <div class="entity-card" style="border-top-color:${MEAC_BORDERS[a.id % MEAC_BORDERS.length]}">
                <div>
                    <h3>${esc(a.nome)}</h3>
                    <p>${esc(a.descricao || 'Sem descrição.')}</p>
                    <div class="entity-meta">${setoresHtml}</div>
                </div>
                ${podeEditar ? `
                <div class="entity-actions">
                    <button class="btn btn-sm btn-outline" onclick="abrirModalAtividade(${a.id})">Editar</button>
                    <button class="btn btn-sm btn-danger-outline" onclick="excluirAtividade(${a.id})">Excluir</button>
                </div>` : ''}
            </div>`;
    }).join('');
}

function abrirModalAtividade(id = null) {
    const item = id ? state.atividades.find((a) => a.id === id) : null;
    const ehDiretoria = isDiretoria();
    const coordIds = new Set(setoresCoordenadosIds());
    const setoresMarcados = new Set(item ? item.setores : []);

    const aviso = ehDiretoria
        ? 'Deixe vazio para atividade aberta a todos os setores.'
        : 'Como coordenador, você pode vincular apenas os setores que coordena.';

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
                <label class="field-label">Setores vinculados</label>
                <p style="margin:0 0 0.45rem;font-size:0.82rem;color:var(--text-muted);">${aviso}</p>
                <div class="check-grid">
                    ${state.setores.map((s) => {
                        const permitido = ehDiretoria || coordIds.has(s.id);
                        return `
                            <label class="check-item ${permitido ? '' : 'disabled'}">
                                <input type="checkbox" name="ativ-setor" value="${s.id}" ${setoresMarcados.has(s.id) ? 'checked' : ''} ${permitido ? '' : 'disabled'}>
                                <span>${esc(s.nome)}</span>
                            </label>`;
                    }).join('')}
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

        const selecionados = Array.from(document.querySelectorAll('input[name="ativ-setor"]:checked')).map((el) => Number(el.value));
        const setoresMudaram = !item ||
            selecionados.length !== item.setores.length ||
            selecionados.some((sid) => !setoresMarcados.has(sid));

        const payload = {
            nome: document.getElementById('ativ-nome').value.trim(),
            descricao: document.getElementById('ativ-descricao').value.trim(),
        };
        if (ehDiretoria || !item || setoresMudaram) {
            payload.setores = selecionados;
        }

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