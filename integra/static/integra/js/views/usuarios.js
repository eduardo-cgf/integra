function renderUsuarios() {
    const rInt = rotulo('integrante');
    const rSet = rotulo('setor').toLowerCase();

    document.getElementById('thead-usuarios').innerHTML = `
        <tr>
            <th>Usuário</th>
            <th>${esc(rInt)} vinculado</th>
            <th>Acesso / Cargos</th>
            <th>Status</th>
            <th>Ações</th>
        </tr>`;

    const busca = document.getElementById('filtro-usr-busca').value.trim().toLowerCase();
    const filtrados = state.usuarios.filter((u) =>
        !busca ||
        (u.username || '').toLowerCase().includes(busca) ||
        (u.email || '').toLowerCase().includes(busca) ||
        (u.integrante_nome || '').toLowerCase().includes(busca)
    );

    const tbody = document.getElementById('tbody-usuarios');
    if (filtrados.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" class="empty-state">Nenhum usuário encontrado.</td></tr>';
        return;
    }

    const souSuper = Boolean(state.me?.is_superuser);

    tbody.innerHTML = filtrados.map((u) => {
        const integrante = state.integrantes.find((i) => i.id === u.integrante_id);
        const badges = [];
        if (u.is_superuser) badges.push('<span class="badge badge-red">Superusuário</span>');
        if (u.compartilhado) badges.push('<span class="badge badge-yellow">Multi-org</span>');
        (integrante?.vinculos_setor || []).forEach((v) => badges.push(badgeVinculo(v)));

        const statusBadge = u.is_active
            ? '<span class="badge badge-green">Ativo</span>'
            : '<span class="badge badge-gray">Inativo</span>';
        const ehProprio = u.id === state.me?.id;
        const podeMexer = souSuper || !u.is_superuser;

        return `
            <tr>
                <td>
                    <strong>${esc(u.username)}</strong>${ehProprio ? ' <span class="badge badge-blue">Você</span>' : ''}<br>
                    <small style="color:var(--text-muted)">${esc(u.email || 'Sem e-mail')}</small>
                </td>
                <td>${u.integrante_nome ? esc(u.integrante_nome) : '<span style="color:var(--text-muted)">Sem vínculo</span>'}</td>
                <td>${badges.join('') || `<span class="badge badge-gray">Sem ${esc(rSet)}/cargo</span>`}</td>
                <td>${statusBadge}</td>
                <td>
                    <div style="display:flex;gap:0.4rem;">
                        ${podeMexer ? `<button class="btn btn-sm btn-outline" onclick="abrirModalUsuario(${u.id})">Editar</button>` : ''}
                        ${(!ehProprio && podeMexer) ? `<button class="btn btn-sm btn-danger-outline" onclick="excluirUsuario(${u.id})">${u.compartilhado ? 'Desvincular' : 'Excluir'}</button>` : ''}
                    </div>
                </td>
            </tr>`;
    }).join('');
}

function abrirModalUsuario(id = null) {
    const item = id ? state.usuarios.find((u) => u.id === id) : null;
    const ehProprio = Boolean(item && item.id === state.me?.id);
    const souSuper = Boolean(state.me?.is_superuser);
    const bloquearGlobais = Boolean(item && item.compartilhado && !souSuper);
    const rInt = rotulo('integrante');

    const disponiveis = state.integrantes.filter((i) => !i.usuario || (item && i.usuario === item.id));
    const opcoesIntegrante = (item ? '<option value="">Nenhum (desvincular)</option>' : `<option value="">Selecione um ${esc(rInt.toLowerCase())}...</option>`) +
        disponiveis.map((i) => `
            <option value="${i.id}" ${item && item.integrante_id === i.id ? 'selected' : ''}>
                ${esc(i.nome)}
            </option>`).join('');

    const avisoCompartilhado = bloquearGlobais
        ? '<div class="info-box">Esta conta também é usada em outra organização. Apenas superusuários podem alterar login, e-mail, senha ou status.</div>'
        : '';

    openModal(item ? `Editar Usuário — ${item.username}` : 'Novo Usuário', `
        <form id="form-usuario">
            ${avisoCompartilhado}
            <div class="form-row">
                <div class="form-group">
                    <label class="field-label" for="usr-username">Nome de usuário (login) *</label>
                    <input type="text" id="usr-username" required value="${esc(item?.username || '')}" ${bloquearGlobais ? 'disabled' : ''}>
                </div>
                <div class="form-group">
                    <label class="field-label" for="usr-email">E-mail</label>
                    <input type="email" id="usr-email" value="${esc(item?.email || '')}" ${bloquearGlobais ? 'disabled' : ''}>
                </div>
            </div>
            <div class="form-row">
                <div class="form-group">
                    <label class="field-label" for="usr-password">
                        ${item ? 'Nova senha (opcional)' : 'Senha (mín. 6 caracteres) *'}
                    </label>
                    <input type="password" id="usr-password" minlength="6" ${item || bloquearGlobais ? '' : 'required'} ${bloquearGlobais ? 'disabled' : ''} placeholder="${item ? 'Deixe vazio para manter' : 'Digite a senha'}">
                </div>
                <div class="form-group">
                    <label class="field-label" for="usr-integrante">${esc(rInt)} vinculado${item ? '' : ' *'}</label>
                    <select id="usr-integrante" ${item ? '' : 'required'}>${opcoesIntegrante}</select>
                </div>
            </div>
            <div class="form-group">
                <label class="check-item ${(ehProprio || bloquearGlobais) ? 'disabled' : ''}">
                    <input type="checkbox" id="usr-active" ${!item || item.is_active ? 'checked' : ''} ${(ehProprio || bloquearGlobais) ? 'disabled' : ''}>
                    <span>Usuário ativo (pode fazer login)</span>
                </label>
            </div>
            <p id="form-usr-erro" class="erro"></p>
            <div class="modal-actions">
                <button type="button" class="btn btn-outline" onclick="closeModal()">Cancelar</button>
                <button type="submit" class="btn btn-primary">${item ? 'Salvar alterações' : 'Criar usuário'}</button>
            </div>
        </form>
    `);

    document.getElementById('form-usuario').addEventListener('submit', async (e) => {
        e.preventDefault();
        const erroEl = document.getElementById('form-usr-erro');
        erroEl.textContent = '';

        const intVal = document.getElementById('usr-integrante').value;
        const payload = {
            integrante_id: intVal ? Number(intVal) : null,
        };

        if (!bloquearGlobais) {
            const senha = document.getElementById('usr-password').value;
            payload.username = document.getElementById('usr-username').value.trim();
            payload.email = document.getElementById('usr-email').value.trim();
            payload.is_active = ehProprio ? true : document.getElementById('usr-active').checked;
            if (senha) payload.password = senha;
        }

        await comBotaoOcupado(e.submitter, async () => {
            try {
                if (item) {
                    await Api.request(`/api/usuarios/${item.id}/`, { method: 'PATCH', body: payload });
                    showToast('Usuário atualizado!', 'success');
                } else {
                    await Api.request('/api/usuarios/', { method: 'POST', body: payload });
                    showToast('Usuário criado!', 'success');
                }
                closeModal();
                await carregarTudo();
            } catch (err) {
                erroEl.textContent = err.message;
            }
        });
    });
}

function abrirModalVincularUsuario() {
    const rInt = rotulo('integrante');
    const disponiveis = state.integrantes.filter((i) => !i.usuario);
    if (disponiveis.length === 0) {
        showToast(`Todos os ${rotulo('integrantes').toLowerCase()} já possuem usuário vinculado.`, 'info');
        return;
    }

    openModal('Vincular conta existente', `
        <form id="form-vincular-usr">
            <div class="info-box">
                Vincule um login já criado em outra organização a um ${esc(rInt.toLowerCase())} desta organização.
            </div>
            <div class="form-group">
                <label class="field-label" for="vinc-username">Nome de usuário (login) *</label>
                <input type="text" id="vinc-username" required placeholder="Ex.: admin">
            </div>
            <div class="form-group">
                <label class="field-label" for="vinc-integrante">${esc(rInt)} nesta organização *</label>
                <select id="vinc-integrante" required>
                    <option value="">Selecione...</option>
                    ${disponiveis.map((i) => `<option value="${i.id}">${esc(i.nome)}</option>`).join('')}
                </select>
            </div>
            <p id="form-vinc-erro" class="erro"></p>
            <div class="modal-actions">
                <button type="button" class="btn btn-outline" onclick="closeModal()">Cancelar</button>
                <button type="submit" class="btn btn-primary">Vincular conta</button>
            </div>
        </form>
    `);

    document.getElementById('form-vincular-usr').addEventListener('submit', async (e) => {
        e.preventDefault();
        const erroEl = document.getElementById('form-vinc-erro');
        erroEl.textContent = '';

        await comBotaoOcupado(e.submitter, async () => {
            try {
                await Api.request('/api/usuarios/vincular_existente/', {
                    method: 'POST',
                    body: {
                        username: document.getElementById('vinc-username').value.trim(),
                        integrante_id: Number(document.getElementById('vinc-integrante').value),
                    },
                });
                showToast('Conta vinculada com sucesso!', 'success');
                closeModal();
                await carregarTudo();
            } catch (err) {
                erroEl.textContent = err.message;
            }
        });
    });
}

async function excluirUsuario(id) {
    const item = state.usuarios.find((u) => u.id === id);
    const acao = item?.compartilhado ? 'desvincular desta organização' : 'excluir';
    const rInt = rotulo('integrante');
    if (!await confirmar(`Deseja ${acao} o usuário "${item?.username}"? O ${rInt.toLowerCase()} NÃO será apagado.`, item?.compartilhado ? 'Desvincular' : 'Excluir')) return;
    try {
        await Api.request(`/api/usuarios/${id}/`, { method: 'DELETE' });
        showToast(item?.compartilhado ? 'Usuário desvinculado.' : 'Usuário excluído.', 'success');
        await carregarTudo();
    } catch (err) {
        showToast(err.message, 'error');
    }
}