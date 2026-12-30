function renderDashboard() {
    document.getElementById('stat-integrantes').textContent = state.integrantes.length;
    document.getElementById('stat-setores').textContent = state.setores.length;
    document.getElementById('stat-atividades').textContent = state.atividades.length;
    document.getElementById('stat-eventos').textContent = state.eventos.length;

    const mostrarAniv = moduloAtivo('aniversariantes');
    const mostrarChamada = moduloAtivo('chamada');
    document.getElementById('card-aniversariantes').classList.toggle('oculto', !mostrarAniv);

    const hoje = new Date();
    const mesAtual = hoje.getMonth() + 1;
    const diaAtual = hoje.getDate();

    if (mostrarAniv) {
        const aniv = state.integrantes
            .filter((i) => i.data_aniversario && Number(i.data_aniversario.split('-')[1]) === mesAtual)
            .sort((a, b) => Number(a.data_aniversario.split('-')[2]) - Number(b.data_aniversario.split('-')[2]));

        const listaAniv = document.getElementById('lista-aniversariantes');
        if (aniv.length === 0) {
            listaAniv.innerHTML = '<div class="empty-state">Nenhum aniversariante neste mês.</div>';
        } else {
            listaAniv.innerHTML = `<ul class="list-clean">${aniv.map((i) => {
                const dia = Number(i.data_aniversario.split('-')[2]);
                const ehHoje = dia === diaAtual;
                return `
                    <li>
                        <div>
                            <strong>${esc(i.nome)}</strong>
                            ${ehHoje ? '<span class="badge badge-orange">Hoje!</span>' : ''}
                        </div>
                        <span class="badge badge-blue">Dia ${String(dia).padStart(2, '0')}</span>
                    </li>`;
            }).join('')}</ul>`;
        }
    }

    const hojeIso = `${hoje.getFullYear()}-${String(mesAtual).padStart(2, '0')}-${String(diaAtual).padStart(2, '0')}`;
    const proximos = state.eventos
        .filter((e) => e.data >= hojeIso)
        .sort((a, b) => `${a.data} ${a.horario || ''}`.localeCompare(`${b.data} ${b.horario || ''}`))
        .slice(0, 5);

    const listaEv = document.getElementById('lista-proximos-eventos');
    const rEv = rotulo('evento').toLowerCase();
    const rAtiv = rotulo('atividade');
    const rChamada = rotulo('chamada');

    if (proximos.length === 0) {
        listaEv.innerHTML = `<div class="empty-state">${estadoVazio('Nada agendado por enquanto.', 'btn-novo-evento')}</div>`;
    } else {
        listaEv.innerHTML = `<ul class="list-clean">${proximos.map((ev) => {
            const ativ = state.atividades.find((a) => a.id === ev.atividade);
            const horaTxt = ev.horario ? ` às ${formatarHora(ev.horario)}` : '';
            const acaoHtml = mostrarChamada
                ? `<button class="btn btn-sm btn-outline" onclick="abrirModalChamada(${ev.id})">${esc(rChamada)} (${(ev.presentes || []).length})</button>`
                : '';
            return `
                <li>
                    <div>
                        <strong>${esc(ativ ? ativ.nome : `${rAtiv} #${ev.atividade}`)}</strong><br>
                        <small style="color:var(--text-muted)">${formatarData(ev.data)}${horaTxt}</small>
                    </div>
                    ${acaoHtml}
                </li>`;
        }).join('')}</ul>`;
    }
}