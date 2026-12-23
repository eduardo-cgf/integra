function renderUsuarios() {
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

    tbody.innerHTML = filtrados.map((u) => {
        const integrante = state.integrantes.find((i) => i.id === u.integrante_id);
        const badges = [];
        if (u.is_superuser) badges.push('<span class="badge badge-red">Superusuário</span>');
        (integrante?.vinculos_setor || []).forEach((v) => badges.push(badgeVinculo(v)));

        const statusBadge = u.is_active
            ? '<span class="badge badge-green">Ativo</span>'
            : '<span class="badge badge-gray">Inativo</span>';
        const ehProprio = u.id === state.me?.id;

        return `
            <tr>
                <td>
                    <strong>${esc(u.username)}</strong>${ehProprio ? ' <span class="badge badge-blue">Você</span>' : ''}<br>
                    <small style="color:var(--text-muted)">${esc(u.email || 'Sem e-mail')}</small>
                </td>
                <td>${u.integrante_nome ? esc(u.integrante_nome) : '<span style="color:var(--text-muted)">Sem vínculo</span>'}</td>
                <td>${badges.join('') || '<span class="badge badge-gray">Sem setor/cargo</span>'}</td>
                <td>${statusBadge}</td>
                <td>
                    <div style="display:flex;gap:0.4rem;">
                        <button class="btn btn-sm btn-outline" onclick="abrirModalUsuario(${u.id})">Editar</button>
                        ${ehProprio ? '' : `<button class="btn btn-sm btn-danger-outline" onclick="excluirUsuario(${u.id})">Excluir</button>`}
                    </div>
                </td>
            </tr>`;
    }).join('');
}

function abrirModalUsuario(id = null) {
    const item = id ? state.usuarios.find((u) => u.id === id) : null;
    const ehProprio = Boolean(item && item.id === state.me?.id);

    const disponiveis = state.integrantes.filter((i) => !i.usuario || (item && i.usuario === item.id));
    const opcoesIntegrante = '<option value="">Nenhum (sem vínculo)</option>' +
        disponiveis.map((i) => `
            <option value="${i.id}" ${item && item.integrante_id === i.id ? 'selected' : ''}>
                ${esc(i.nome)}
            </option>`).join('');

    openModal(item ? `Editar Usuário — ${item.username}` : 'Novo Usuário', `
        <form id="form-usuario">
            <div class="form-row">
                <div class="form-group">
                    <label class="field-label" for="usr-username">Nome de usuário (login) *</label>
                    <input type="text" id="usr-username" required value="${esc(item?.username || '')}">
                </div>
                <div class="form-group">
                    <label class="field-label" for="usr-email">E-mail</label>
                    <input type="email" id="usr-email" value="${esc(item?.email || '')}">
                </div>
            </div>
            <div class="form-row">
                <div class="form-group">
                    <label class="field-label" for="usr-password">
                        ${item ? 'Nova senha (opcional)' : 'Senha (mín. 6 caracteres) *'}
                    </label>
                    <input type="password" id="usr-password" minlength="6" ${item ? '' : 'required'} placeholder="${item ? 'Deixe vazio para manter' : 'Digite a senha'}">
                </div>
                <div class="form-group">
                    <label class="field-label" for="usr-integrante">Integrante vinculado (1:1)</label>
                    <select id="usr-integrante">${opcoesIntegrante}</select>
                </div>
            </div>
            <div class="form-group">
                <label class="check-item ${ehProprio ? 'disabled' : ''}">
                    <input type="checkbox" id="usr-active" ${!item || item.is_active ? 'checked' : ''} ${ehProprio ? 'disabled' : ''}>
                    <span>Usuário ativo (pode fazer login no sistema)</span>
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

        const senha = document.getElementById('usr-password').value;
        const intVal = document.getElementById('usr-integrante').value;
        const payload = {
            username: document.getElementById('usr-username').value.trim(),
            email: document.getElementById('usr-email').value.trim(),
            integrante_id: intVal ? Number(intVal) : null,
            is_active: ehProprio ? true : document.getElementById('usr-active').checked,
        };
        if (senha) payload.password = senha;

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
}

async function excluirUsuario(id) {
    const item = state.usuarios.find((u) => u.id === id);
    if (!confirm(`Deseja excluir o usuário "${item?.username}"? O integrante vinculado NÃO será apagado.`)) return;
    try {
        await Api.request(`/api/usuarios/${id}/`, { method: 'DELETE' });
        showToast('Usuário excluído.', 'success');
        await carregarTudo();
    } catch (err) {
        showToast(err.message, 'error');
    }
}