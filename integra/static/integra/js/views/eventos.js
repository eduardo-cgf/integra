function renderEventos() {
    const mostrarChamada = moduloAtivo('chamada');
    const rAtiv = rotulo('atividade');
    const rEv = rotulo('evento');
    const rChamada = rotulo('chamada');

    document.getElementById('thead-eventos').innerHTML = `
        <tr>
            <th>${esc(rAtiv)}</th>
            <th>Data</th>
            <th>Horário</th>
            ${mostrarChamada ? '<th>Presenças</th>' : ''}
            <th>Ações</th>
        </tr>`;

    const ativFiltro = document.getElementById('filtro-ev-atividade').value;
    const filtrados = state.eventos.filter((e) => !ativFiltro || e.atividade === Number(ativFiltro));

    const cols = mostrarChamada ? 5 : 4;
    const tbody = document.getElementById('tbody-eventos');
    if (filtrados.length === 0) {
        tbody.innerHTML = `<tr><td colspan="${cols}" class="empty-state">Nenhum ${esc(rEv.toLowerCase())} encontrado.</td></tr>`;
        return;
    }

    tbody.innerHTML = filtrados.map((ev) => {
        const ativ = state.atividades.find((a) => a.id === ev.atividade);
        const setoresAtiv = ativ?.setores || [];
        const setoresHtml = setoresAtiv.length
            ? setoresAtiv.map(badgeSetor).join('')
            : '<span class="badge badge-orange">Geral</span>';

        return `
            <tr>
                <td>
                    <strong>${esc(ativ ? ativ.nome : `${rAtiv} #${ev.atividade}`)}</strong><br>
                    <div>${setoresHtml}</div>
                </td>
                <td>${formatarData(ev.data)}</td>
                <td>${formatarHora(ev.horario)}</td>
                ${mostrarChamada ? `<td><span class="badge badge-green">${(ev.presentes || []).length} presente(s)</span></td>` : ''}
                <td>
                    <div style="display:flex;gap:0.4rem;flex-wrap:wrap;">
                        ${mostrarChamada ? `<button class="btn btn-sm btn-success" onclick="abrirModalChamada(${ev.id})">Fazer ${esc(rChamada)}</button>` : ''}
                        <button class="btn btn-sm btn-outline" onclick="abrirModalEvento(${ev.id})">Editar</button>
                        <button class="btn btn-sm btn-danger-outline" onclick="excluirEvento(${ev.id})">Excluir</button>
                    </div>
                </td>
            </tr>`;
    }).join('');
}

function abrirModalEvento(id = null) {
    const item = id ? state.eventos.find((e) => e.id === id) : null;
    const rAtiv = rotulo('atividade');
    const rEv = rotulo('evento');

    if (state.atividades.length === 0) {
        showToast(`Cadastre ao menos uma ${rAtiv.toLowerCase()} antes de criar um ${rEv.toLowerCase()}.`, 'error');
        return;
    }

    const opcoesAtiv = state.atividades.map((a) =>
        `<option value="${a.id}" ${item && item.atividade === a.id ? 'selected' : ''}>${esc(a.nome)}</option>`
    ).join('');

    openModal(item ? `Editar ${rEv}` : `Novo ${rEv}`, `
        <form id="form-evento">
            <div class="form-group">
                <label class="field-label">${esc(rAtiv)} *</label>
                <select id="ev-atividade" required>${opcoesAtiv}</select>
            </div>
            <div class="form-row">
                <div class="form-group">
                    <label class="field-label">Data *</label>
                    <input type="date" id="ev-data" required value="${esc(item?.data || '')}">
                </div>
                <div class="form-group">
                    <label class="field-label">Horário</label>
                    <input type="time" id="ev-horario" value="${esc(item?.horario ? formatarHora(item.horario) : '')}">
                </div>
            </div>
            <p id="form-ev-erro" class="erro"></p>
            <div class="modal-actions">
                <button type="button" class="btn btn-outline" onclick="closeModal()">Cancelar</button>
                <button type="submit" class="btn btn-primary">${item ? 'Salvar alterações' : `Agendar ${esc(rEv.toLowerCase())}`}</button>
            </div>
        </form>
    `);

    document.getElementById('form-evento').addEventListener('submit', async (e) => {
        e.preventDefault();
        const erroEl = document.getElementById('form-ev-erro');
        erroEl.textContent = '';

        const horarioRaw = document.getElementById('ev-horario').value;
        const payload = {
            atividade: Number(document.getElementById('ev-atividade').value),
            data: document.getElementById('ev-data').value,
            horario: horarioRaw ? (horarioRaw.length === 5 ? `${horarioRaw}:00` : horarioRaw) : null,
        };

        await comBotaoOcupado(e.submitter, async () => {
            try {
                if (item) {
                    await Api.request(`/api/eventos/${item.id}/`, { method: 'PATCH', body: payload });
                    showToast(`${rEv} atualizado!`, 'success');
                } else {
                    await Api.request('/api/eventos/', { method: 'POST', body: { ...payload, presentes: [] } });
                    showToast(`${rEv} agendado!`, 'success');
                }
                closeModal();
                await carregarTudo();
            } catch (err) {
                erroEl.textContent = err.message;
            }
        });
    });
}

function abrirModalChamada(eventoId) {
    const evento = state.eventos.find((e) => e.id === eventoId);
    if (!evento) return;

    const rChamada = rotulo('chamada');
    const rInt = rotulo('integrante').toLowerCase();
    const rInts = rotulo('integrantes').toLowerCase();
    const rSets = rotulo('setores').toLowerCase();

    const ativ = state.atividades.find((a) => a.id === evento.atividade);
    const setoresAtiv = ativ?.setores || [];
    const presentesSet = new Set(evento.presentes || []);

    const elegiveis = setoresAtiv.length === 0
        ? state.integrantes
        : state.integrantes.filter((i) => (i.setores || []).some((sid) => setoresAtiv.includes(sid)));

    const nomesSetores = setoresAtiv
        .map((sid) => state.setores.find((s) => s.id === sid)?.nome)
        .filter(Boolean)
        .join(', ');

    const avisoRegra = setoresAtiv.length === 0
        ? `Aberta: todos os ${rInts} da organização podem participar.`
        : `Restrito aos ${rSets} vinculados: ${nomesSetores}.`;

    openModal(`${rChamada} — ${ativ ? ativ.nome : rotulo('evento')} (${formatarData(evento.data)})`, `
        <div class="info-box">${esc(avisoRegra)}</div>
        <div class="toolbar">
            <input type="text" id="chamada-busca" placeholder="Filtrar ${esc(rInt)} pelo nome...">
            <button type="button" class="btn btn-sm btn-outline" id="btn-marcar-todos">Marcar todos</button>
            <button type="button" class="btn btn-sm btn-outline" id="btn-desmarcar-todos">Limpar</button>
        </div>
        <p style="margin:0 0 0.5rem;font-size:0.88rem;font-weight:700;color:var(--color-dark);">
            Selecionados: <span id="chamada-contador">${presentesSet.size}</span> de ${elegiveis.length}
        </p>
        <div class="check-grid" id="chamada-lista" style="max-height:290px;"></div>
        <p id="chamada-erro" class="erro"></p>
        <div class="modal-actions">
            <button type="button" class="btn btn-outline" onclick="closeModal()">Cancelar</button>
            <button type="button" class="btn btn-success" id="btn-salvar-chamada">Salvar presença</button>
        </div>
    `);

    function renderListaChamada() {
        const termo = document.getElementById('chamada-busca').value.trim().toLowerCase();
        const visiveis = elegiveis.filter((i) => i.nome.toLowerCase().includes(termo));
        const box = document.getElementById('chamada-lista');

        if (visiveis.length === 0) {
            box.innerHTML = `<div class="empty-state" style="grid-column:1/-1">Nenhum ${esc(rInt)} elegível encontrado.</div>`;
            return;
        }

        box.innerHTML = visiveis.map((i) => `
            <label class="check-item">
                <input type="checkbox" class="cb-presenca" value="${i.id}" ${presentesSet.has(i.id) ? 'checked' : ''}>
                <span>${esc(i.nome)}</span>
            </label>
        `).join('');

        box.querySelectorAll('.cb-presenca').forEach((cb) => {
            cb.addEventListener('change', () => {
                const iid = Number(cb.value);
                if (cb.checked) presentesSet.add(iid);
                else presentesSet.delete(iid);
                document.getElementById('chamada-contador').textContent = presentesSet.size;
            });
        });
    }

    document.getElementById('chamada-busca').addEventListener('input', renderListaChamada);
    document.getElementById('btn-marcar-todos').addEventListener('click', () => {
        elegiveis.forEach((i) => presentesSet.add(i.id));
        document.getElementById('chamada-contador').textContent = presentesSet.size;
        renderListaChamada();
    });
    document.getElementById('btn-desmarcar-todos').addEventListener('click', () => {
        presentesSet.clear();
        document.getElementById('chamada-contador').textContent = 0;
        renderListaChamada();
    });

    document.getElementById('btn-salvar-chamada').addEventListener('click', async (e) => {
        const erroEl = document.getElementById('chamada-erro');
        erroEl.textContent = '';
        await comBotaoOcupado(e.currentTarget, async () => {
            try {
                await Api.request(`/api/eventos/${evento.id}/`, {
                    method: 'PATCH',
                    body: { presentes: Array.from(presentesSet) },
                });
                showToast('Presenças salvas com sucesso!', 'success');
                closeModal();
                await carregarTudo();
            } catch (err) {
                erroEl.textContent = err.message;
            }
        });
    });

    renderListaChamada();
}

async function excluirEvento(id) {
    const n = state.eventos.find((e) => e.id === id)?.presentes?.length || 0;
    if (!await confirmar(`Excluir este item da agenda? A lista de presença (${n}) será apagada.`)) return;
    try {
        await Api.request(`/api/eventos/${id}/`, { method: 'DELETE' });
        showToast(`${rotulo('evento')} excluído.`, 'success');
        await carregarTudo();
    } catch (err) {
        showToast(err.message, 'error');
    }
}