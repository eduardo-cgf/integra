function renderAtividades() {
    const setorFiltro = document.getElementById('filtro-ativ-setor').value;
    const filtradas = state.atividades.filter((a) => {
        if (!setorFiltro) return true;
        if (setorFiltro === 'ABERTA') return (a.setores || []).length === 0;
        return (a.setores || []).includes(Number(setorFiltro));
    });

    const grid = document.getElementById('grid-atividades');
    if (filtradas.length === 0) {
        const msg = state.atividades.length
            ? 'Nenhum resultado para esse filtro.'
            : estadoVazio(`Ainda não há ${rotulo('atividades').toLowerCase()}.`, 'btn-nova-atividade');
        grid.innerHTML = `<div class="card empty-state">${msg}</div>`;
        return;
    }

    grid.innerHTML = filtradas.map((a) => {
        const setoresHtml = (a.setores || []).length
            ? a.setores.map(badgeSetor).join('')
            : '<span class="badge badge-orange">Aberta a todos</span>';
        const podeEditar = podeEditarAtividade(a);

        return `
            <div class="entity-card" style="border-top-color:${getCorBorda(a.id)}">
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
    const admin = isAdmin();
    const permitidosIds = new Set(setoresGerenciaAtividadesIds());
    const setoresMarcados = new Set(item ? item.setores : []);
    const rAtiv = rotulo('atividade');
    const rSets = rotulo('setores');

    const aviso = admin
        ? `Deixe vazio para ${rAtiv.toLowerCase()} aberta a todos os ${rSets.toLowerCase()}.`
        : `Você pode vincular apenas os ${rSets.toLowerCase()} em que seu cargo tem permissão de gestão.`;

    openModal(item ? `Editar ${rAtiv}` : `Nova ${rAtiv}`, `
        <form id="form-atividade">
            <div class="form-group">
                <label class="field-label">Nome *</label>
                <input type="text" id="ativ-nome" required value="${esc(item?.nome || '')}">
            </div>
            <div class="form-group">
                <label class="field-label">Descrição</label>
                <textarea id="ativ-descricao">${esc(item?.descricao || '')}</textarea>
            </div>
            <div class="form-group">
                <label class="field-label">${esc(rSets)} vinculados</label>
                <p style="margin:0 0 0.45rem;font-size:0.82rem;color:var(--text-muted);">${esc(aviso)}</p>
                <div class="check-grid">
                    ${state.setores.map((s) => {
                        const permitido = admin || permitidosIds.has(s.id);
                        return `
                            <label class="check-item ${permitido ? '' : 'disabled'}">
                                <input type="checkbox" name="ativ-setor" value="${s.id}" ${setoresMarcados.has(s.id) ? 'checked' : ''} ${permitido ? '' : 'disabled'}>
                                <span>${esc(s.nome)}</span>
                            </label>`;
                    }).join('') || `<span style="color:var(--text-muted)">Nenhum ${esc(rotulo('setor').toLowerCase())} cadastrado.</span>`}
                </div>
            </div>
            <p id="form-ativ-erro" class="erro"></p>
            <div class="modal-actions">
                <button type="button" class="btn btn-outline" onclick="closeModal()">Cancelar</button>
                <button type="submit" class="btn btn-primary">${item ? 'Salvar alterações' : `Criar ${esc(rAtiv.toLowerCase())}`}</button>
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
        if (admin || !item || setoresMudaram) {
            payload.setores = selecionados;
        }

        await comBotaoOcupado(e.submitter, async () => {
            try {
                if (item) {
                    await Api.request(`/api/atividades/${item.id}/`, { method: 'PATCH', body: payload });
                    showToast(`${rAtiv} atualizada!`, 'success');
                } else {
                    await Api.request('/api/atividades/', { method: 'POST', body: payload });
                    showToast(`${rAtiv} criada!`, 'success');
                }
                closeModal();
                await carregarTudo();
            } catch (err) {
                erroEl.textContent = err.message;
            }
        });
    });
}

async function excluirAtividade(id) {
    const n = state.eventos.filter((e) => e.atividade === id).length;
    if (!await confirmar(`Excluir "${item?.nome}"? Isso apaga também ${n} evento(s) e suas presenças.`)) return;
    try {
        await Api.request(`/api/atividades/${id}/`, { method: 'DELETE' });
        showToast(`${rotulo('atividade')} excluída.`, 'success');
        await carregarTudo();
    } catch (err) {
        showToast(err.message, 'error');
    }
}