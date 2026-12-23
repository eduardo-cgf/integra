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

    const ehDiretoria = isDiretoria();

    tbody.innerHTML = filtrados.map((i) => {
        const anjo = state.integrantes.find((a) => a.id === i.anjo);
        const vinculos = i.vinculos_setor || [];
        const setoresHtml = vinculos.length
            ? vinculos.map(badgeVinculo).join('')
            : ((i.setores || []).length ? i.setores.map(badgeSetor).join('') : '<span class="badge badge-gray">Sem setor</span>');
        const userTag = i.usuario_username
            ? ` <span class="badge badge-gray">@${esc(i.usuario_username)}</span>`
            : '';

        return `
            <tr>
                <td>
                    <strong>${esc(i.nome)}</strong>${userTag}<br>
                    <small style="color:var(--text-muted)">${esc(i.email || 'Sem e-mail')}</small>
                </td>
                <td>${esc(i.celular || '-')}</td>
                <td>${formatarData(i.data_aniversario)}</td>
                <td>${anjo ? `<span class="badge badge-purple">${esc(anjo.nome)}</span>` : '-'}</td>
                <td>${setoresHtml}</td>
                <td>
                    <div style="display:flex;gap:0.4rem;">
                        <button class="btn btn-sm btn-outline" onclick="abrirModalIntegrante(${i.id})">Editar</button>
                        ${ehDiretoria ? `<button class="btn btn-sm btn-danger-outline" onclick="excluirIntegrante(${i.id})">Excluir</button>` : ''}
                    </div>
                </td>
            </tr>`;
    }).join('');
}

function abrirModalIntegrante(id = null) {
    const item = id ? state.integrantes.find((i) => i.id === id) : null;
    const ehDiretoria = isDiretoria();

    const vinculosMap = new Map();
    if (item?.vinculos_setor?.length) {
        item.vinculos_setor.forEach((v) => vinculosMap.set(v.setor, v.cargo));
    } else if (item?.setores?.length) {
        item.setores.forEach((sid) => vinculosMap.set(sid, 'TRABALHADOR'));
    }

    const atividadesMarcadas = new Set(item ? item.atividades : []);

    const opcoesAnjo = '<option value="">Nenhum</option>' + state.integrantes
        .filter((i) => !item || i.id !== item.id)
        .map((i) => `<option value="${i.id}" ${item && item.anjo === i.id ? 'selected' : ''}>${esc(i.nome)}</option>`)
        .join('');

    const blocoSetoresHtml = ehDiretoria
        ? `
            <div class="vinculo-list" id="int-vinculos-list">
                ${state.setores.map((s) => {
                    const ativo = vinculosMap.has(s.id);
                    const cargo = vinculosMap.get(s.id) || 'TRABALHADOR';
                    const tagDir = s.is_diretoria ? ' <span class="badge badge-red">Admin</span>' : '';
                    return `
                        <div class="vinculo-row">
                            <label>
                                <input type="checkbox" class="cb-vinculo-setor" value="${s.id}" ${ativo ? 'checked' : ''}>
                                <span>${esc(s.nome)}${tagDir}</span>
                            </label>
                            <select class="cargo-select" data-setor="${s.id}" ${ativo ? '' : 'disabled'}>
                                <option value="TRABALHADOR" ${cargo === 'TRABALHADOR' ? 'selected' : ''}>Trabalhador</option>
                                <option value="COORDENADOR" ${cargo === 'COORDENADOR' ? 'selected' : ''}>Coordenador</option>
                            </select>
                        </div>`;
                }).join('') || '<span style="color:var(--text-muted)">Cadastre setores primeiro.</span>'}
            </div>`
        : `
            <div style="padding:0.5rem 0;">
                ${(item?.vinculos_setor || []).map(badgeVinculo).join('') || '<span class="badge badge-gray">Sem setor</span>'}
                <div style="margin-top:0.35rem;font-size:0.82rem;color:var(--text-muted);">
                    Apenas a Diretoria pode alterar setores e cargos.
                </div>
            </div>`;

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
                <label class="field-label">Setores &amp; Cargos</label>
                ${blocoSetoresHtml}
            </div>
            <div class="form-group">
                <label class="field-label">Atividades (disponíveis conforme os setores vinculados)</label>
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

    function atualizarAtividadesCompativeis() {
        const setoresAtuais = new Set(vinculosMap.keys());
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

    if (ehDiretoria) {
        document.querySelectorAll('.cb-vinculo-setor').forEach((cb) => {
            const sid = Number(cb.value);
            const selCargo = document.querySelector(`.cargo-select[data-setor="${sid}"]`);

            cb.addEventListener('change', () => {
                if (cb.checked) {
                    vinculosMap.set(sid, selCargo.value);
                    selCargo.disabled = false;
                } else {
                    vinculosMap.delete(sid);
                    selCargo.disabled = true;
                }
                atualizarAtividadesCompativeis();
            });

            selCargo.addEventListener('change', () => {
                if (cb.checked) {
                    vinculosMap.set(sid, selCargo.value);
                }
            });
        });
    }

    atualizarAtividadesCompativeis();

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
            atividades: Array.from(document.querySelectorAll('input[name="int-atividade"]:checked')).map((el) => Number(el.value)),
        };

        if (ehDiretoria) {
            payload.vinculos = Array.from(vinculosMap.entries()).map(([setor, cargo]) => ({ setor, cargo }));
        }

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