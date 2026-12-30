function renderIntegrantes() {
    const mostrarAnjo = moduloAtivo('anjo');
    const rInt = rotulo('integrante');
    const rInts = rotulo('integrantes');
    const rSets = rotulo('setores');
    const rAnjo = rotulo('anjo');

    document.getElementById('thead-integrantes').innerHTML = `
        <tr>
            <th>Nome</th>
            <th>Celular</th>
            <th>Aniversário</th>
            ${mostrarAnjo ? `<th>${esc(rAnjo)}</th>` : ''}
            <th>${esc(rSets)} &amp; Cargos</th>
            <th>Ações</th>
        </tr>`;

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

    const cols = mostrarAnjo ? 6 : 5;
    const tbody = document.getElementById('tbody-integrantes');
    if (filtrados.length === 0) {
        const msg = state.integrantes.length
            ? 'Nenhum resultado para essa busca.'
            : estadoVazio(`Ainda não há ${rInts.toLowerCase()}.`, 'btn-novo-integrante');
        tbody.innerHTML = `<tr><td colspan="${cols}" class="empty-state">${msg}</td></tr>`;
        return;
    }

    const admin = isAdmin();

    tbody.innerHTML = filtrados.map((i) => {
        const anjo = mostrarAnjo ? state.integrantes.find((a) => a.id === i.anjo) : null;
        const vinculos = i.vinculos_setor || [];
        const setoresHtml = vinculos.length
            ? vinculos.map(badgeVinculo).join('')
            : ((i.setores || []).length
                ? i.setores.map(badgeSetor).join('')
                : `<span class="badge badge-gray">Sem ${esc(rotulo('setor').toLowerCase())}</span>`);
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
                ${mostrarAnjo ? `<td>${anjo ? `<span class="badge badge-purple">${esc(anjo.nome)}</span>` : '-'}</td>` : ''}
                <td>${setoresHtml}</td>
                <td>
                    <div style="display:flex;gap:0.4rem;">
                        <button class="btn btn-sm btn-outline" onclick="abrirModalIntegrante(${i.id})">Editar</button>
                        ${admin ? `<button class="btn btn-sm btn-danger-outline" onclick="excluirIntegrante(${i.id})">Excluir</button>` : ''}
                    </div>
                </td>
            </tr>`;
    }).join('');
}

function abrirModalIntegrante(id = null) {
    const item = id ? state.integrantes.find((i) => i.id === id) : null;
    const admin = isAdmin();
    const mostrarAnjo = moduloAtivo('anjo');
    const rInt = rotulo('integrante');
    const rSet = rotulo('setor');
    const rSets = rotulo('setores');
    const rAtivs = rotulo('atividades');
    const rAnjo = rotulo('anjo');
    const rAdmin = rotulo('admin_label');
    const cargoPadraoId = state.cargos[0]?.id || null;

    const vinculosMap = new Map();
    if (item?.vinculos_setor?.length) {
        item.vinculos_setor.forEach((v) => vinculosMap.set(v.setor, Number(v.cargo)));
    } else if (item?.setores?.length && cargoPadraoId) {
        item.setores.forEach((sid) => vinculosMap.set(sid, cargoPadraoId));
    }

    const atividadesMarcadas = new Set(item ? item.atividades : []);

    const opcoesAnjo = '<option value="">Nenhum</option>' + state.integrantes
        .filter((i) => !item || i.id !== item.id)
        .map((i) => `<option value="${i.id}" ${item && item.anjo === i.id ? 'selected' : ''}>${esc(i.nome)}</option>`)
        .join('');

    const blocoSetoresHtml = admin
        ? (state.cargos.length === 0
            ? `<div class="info-box">Cadastre ao menos um cargo na aba <strong>Cargos</strong> antes de vincular ${esc(rSets.toLowerCase())}.</div>`
            : `
                <div class="vinculo-list" id="int-vinculos-list">
                    ${state.setores.map((s) => {
                        const ativo = vinculosMap.has(s.id);
                        const cargoAtualId = vinculosMap.get(s.id) || cargoPadraoId;
                        const tagDir = s.is_diretoria ? ` <span class="badge badge-red">Admin</span>` : '';
                        const optsCargo = state.cargos.map((c) => `
                            <option value="${c.id}" ${Number(cargoAtualId) === c.id ? 'selected' : ''}>${esc(c.nome)}</option>
                        `).join('');
                        return `
                            <div class="vinculo-row">
                                <label>
                                    <input type="checkbox" class="cb-vinculo-setor" value="${s.id}" ${ativo ? 'checked' : ''}>
                                    <span>${esc(s.nome)}${tagDir}</span>
                                </label>
                                <select class="cargo-select" data-setor="${s.id}" ${ativo ? '' : 'disabled'}>
                                    ${optsCargo}
                                </select>
                            </div>`;
                    }).join('') || `<span style="color:var(--text-muted)">Cadastre ${esc(rSets.toLowerCase())} primeiro.</span>`}
                </div>`)
        : `
            <div style="padding:0.5rem 0;">
                ${(item?.vinculos_setor || []).map(badgeVinculo).join('') || `<span class="badge badge-gray">Sem ${esc(rSet.toLowerCase())}</span>`}
                <div style="margin-top:0.35rem;font-size:0.82rem;color:var(--text-muted);">
                    Apenas ${esc(rAdmin)} pode alterar ${esc(rSets.toLowerCase())} e cargos.
                </div>
            </div>`;

    const campoAnjoHtml = mostrarAnjo
        ? `
            <div class="form-group">
                <label class="field-label">${esc(rAnjo)}</label>
                <select id="int-anjo">${opcoesAnjo}</select>
            </div>`
        : '';

    const html = `
        <form id="form-integrante">
            <div class="form-group">
                <label class="field-label">Nome completo *</label>
                <input type="text" id="int-nome" required value="${esc(item?.nome || '')}">
            </div>
            <div class="form-row">
                <div class="form-group">
                    <label class="field-label">Data de aniversário</label>
                    <input type="date" id="int-aniversario" value="${esc(item?.data_aniversario || '')}">
                </div>
                <div class="form-group">
                    <label class="field-label">Celular</label>
                    <input type="text" id="int-celular" placeholder="(62) 99999-0000" value="${esc(item?.celular || '')}">
                </div>
            </div>
            <div class="${mostrarAnjo ? 'form-row' : ''}">
                <div class="form-group">
                    <label class="field-label">E-mail</label>
                    <input type="email" id="int-email" value="${esc(item?.email || '')}">
                </div>
                ${campoAnjoHtml}
            </div>
            <div class="form-group">
                <label class="field-label">${esc(rSets)} &amp; Cargos</label>
                ${blocoSetoresHtml}
            </div>
            <div class="form-group">
                <label class="field-label">${esc(rAtivs)} (disponíveis conforme os ${esc(rSets.toLowerCase())} vinculados ou abertas)</label>
                <div class="check-grid" id="int-atividades-grid"></div>
            </div>
            <p id="form-int-erro" class="erro"></p>
            <div class="modal-actions">
                <button type="button" class="btn btn-outline" onclick="closeModal()">Cancelar</button>
                <button type="submit" class="btn btn-primary">${item ? 'Salvar alterações' : `Cadastrar ${esc(rInt.toLowerCase())}`}</button>
            </div>
        </form>
    `;

    openModal(item ? `Editar ${rInt}` : `Novo ${rInt}`, html);

    function atualizarAtividadesCompativeis() {
        const setoresAtuais = new Set(vinculosMap.keys());
        const grid = document.getElementById('int-atividades-grid');
        if (state.atividades.length === 0) {
            grid.innerHTML = `<span style="color:var(--text-muted)">Nenhuma ${esc(rotulo('atividade').toLowerCase())} cadastrada.</span>`;
            return;
        }

        grid.innerHTML = state.atividades.map((a) => {
            const aberta = (a.setores || []).length === 0;
            const compativel = aberta || (a.setores || []).some((sid) => setoresAtuais.has(sid));
            const checked = compativel && atividadesMarcadas.has(a.id);
            return `
                <label class="check-item ${compativel ? '' : 'disabled'}" title="${compativel ? '' : `Marque um ${rSet.toLowerCase()} vinculado para habilitar`}">
                    <input type="checkbox" name="int-atividade" value="${a.id}" ${checked ? 'checked' : ''} ${compativel ? '' : 'disabled'}>
                    <span>${esc(a.nome)}${aberta ? ' <small style="opacity:.6">(geral)</small>' : ''}</span>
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

    if (admin) {
        document.querySelectorAll('.cb-vinculo-setor').forEach((cb) => {
            const sid = Number(cb.value);
            const selCargo = document.querySelector(`.cargo-select[data-setor="${sid}"]`);

            cb.addEventListener('change', () => {
                if (cb.checked) {
                    vinculosMap.set(sid, Number(selCargo.value));
                    selCargo.disabled = false;
                } else {
                    vinculosMap.delete(sid);
                    selCargo.disabled = true;
                }
                atualizarAtividadesCompativeis();
            });

            selCargo.addEventListener('change', () => {
                if (cb.checked) {
                    vinculosMap.set(sid, Number(selCargo.value));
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
            data_aniversario: document.getElementById('int-aniversario').value || null,
            celular: document.getElementById('int-celular').value.trim() || null,
            email: document.getElementById('int-email').value.trim() || null,
            atividades: Array.from(document.querySelectorAll('input[name="int-atividade"]:checked')).map((el) => Number(el.value)),
        };

        if (mostrarAnjo) {
            const anjoVal = document.getElementById('int-anjo').value;
            payload.anjo = anjoVal ? Number(anjoVal) : null;
        }

        if (admin && state.cargos.length > 0) {
            payload.vinculos = Array.from(vinculosMap.entries()).map(([setor, cargo]) => ({
                setor,
                cargo: Number(cargo),
            }));
        }

        await comBotaoOcupado(e.submitter, async () => {
            try {
                if (item) {
                    await Api.request(`/api/integrantes/${item.id}/`, { method: 'PATCH', body: payload });
                    showToast(`${rInt} atualizado com sucesso!`, 'success');
                } else {
                    await Api.request('/api/integrantes/', { method: 'POST', body: payload });
                    showToast(`${rInt} cadastrado com sucesso!`, 'success');
                }
                closeModal();
                await carregarTudo();
            } catch (err) {
                erroEl.textContent = err.message;
            }
        });
    });
}

async function excluirIntegrante(id) {
    const n = state.eventos.filter((e) => (e.presentes || []).includes(id)).length;
    if (!await confirmar(`Excluir "${item?.nome}"? Os vínculos e ${n} registro(s) de presença serão apagados.`)) return;
    try {
        await Api.request(`/api/integrantes/${id}/`, { method: 'DELETE' });
        showToast(`${rotulo('integrante')} excluído.`, 'success');
        await carregarTudo();
    } catch (err) {
        showToast(err.message, 'error');
    }
}