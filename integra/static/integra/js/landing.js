(() => {
    const HEX_RE = /^#[0-9A-Fa-f]{6}$/;
    let plataformaCfg = null;

    const esc = (v) => String(v ?? '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');

    const safeHex = (cor, fallback) => (HEX_RE.test(String(cor || '')) ? cor : fallback);

    const safeUrl = (url) => {
        if (!url) return '';
        const s = String(url).trim();
        return (s.startsWith('/') || /^https?:\/\//i.test(s)) ? s : '';
    };

    const iniciais = (nome) => {
        const partes = String(nome || 'I').trim().split(/\s+/).filter(Boolean);
        if (!partes.length) return 'I';
        if (partes.length === 1) return partes[0].slice(0, 2).toUpperCase();
        return (partes[0][0] + partes[partes.length - 1][0]).toUpperCase();
    };

    const setMsg = (id, text, tipo = '') => {
        const el = document.getElementById(id);
        el.textContent = text || '';
        el.className = tipo ? `msg ${tipo}` : 'msg';
    };

    function aplicarConfigPlataforma(cfg) {
        plataformaCfg = cfg;
        const p = safeHex(cfg.cor_primaria, '#0077b6');
        const s = safeHex(cfg.cor_secundaria, '#6b5ba6');
        const a = safeHex(cfg.cor_destaque, '#f27d0c');

        document.documentElement.style.setProperty('--color-primary', p);
        document.documentElement.style.setProperty('--color-secondary', s);
        document.documentElement.style.setProperty('--color-accent', a);

        const nome = cfg.nome_plataforma || 'Integra';
        document.title = `${nome} — Plataforma`;
        document.getElementById('plat-nome').textContent = nome;
        document.getElementById('hero-titulo').textContent = nome;
        document.getElementById('plat-subtitulo').textContent = cfg.subtitulo || '';
        document.getElementById('hero-descricao').textContent = cfg.descricao || '';
        document.getElementById('footer-text').textContent = `${nome} — Plataforma modular de gestão`;

        const logoEl = document.getElementById('plat-logo');
        const badgeEl = document.getElementById('plat-badge');
        const simboloEl = document.getElementById('plat-simbolo');
        const faviconEl = document.getElementById('favicon-link');

        const logoUrl = safeUrl(cfg.logo);
        const simboloUrl = safeUrl(cfg.simbolo);

        if (logoUrl) {
            logoEl.src = logoUrl;
            logoEl.classList.remove('oculto');
            badgeEl.classList.add('oculto');
        } else {
            logoEl.classList.add('oculto');
            badgeEl.textContent = iniciais(nome);
            badgeEl.classList.remove('oculto');
        }

        if (simboloUrl) {
            simboloEl.src = simboloUrl;
            simboloEl.classList.remove('oculto');
            faviconEl.href = simboloUrl;
        } else {
            simboloEl.classList.add('oculto');
            if (logoUrl) faviconEl.href = logoUrl;
        }

        // Preenche formulário de identidade
        document.getElementById('cfg-nome').value = nome;
        document.getElementById('cfg-subtitulo').value = cfg.subtitulo || '';
        document.getElementById('cfg-descricao').value = cfg.descricao || '';
        document.getElementById('cfg-cor1').value = p;
        document.getElementById('cfg-cor2').value = s;
        document.getElementById('cfg-cor3').value = a;
    }

    function renderOrganizacoes(orgs) {
        const grid = document.getElementById('org-grid');
        document.getElementById('org-count').textContent = String(orgs.length);

        if (!orgs.length) {
            grid.innerHTML = '<div class="empty-state">Nenhum subsistema visível no momento.</div>';
            return;
        }

        grid.innerHTML = orgs.map((org) => {
            const accent = safeHex(org.cor_primaria, '#0077b6');
            const img = safeUrl(org.simbolo || org.logo);
            const isSuper = Object.prototype.hasOwnProperty.call(org, 'visivel_na_landing');
            const badges = [];
            if (isSuper && !org.ativa) badges.push('<span class="badge danger">Inativa</span>');
            if (isSuper && !org.visivel_na_landing) badges.push('<span class="badge warn">Oculta da vitrine</span>');

            const btnToggleVis = isSuper
                ? `<button type="button" class="btn btn-outline btn-sm btn-toggle-vis" data-slug="${esc(org.slug)}" data-visivel="${org.visivel_na_landing ? '1' : '0'}">${org.visivel_na_landing ? 'Ocultar' : 'Exibir'}</button>`
                : '';

            return `
                <article class="org-card" style="--card-accent:${accent};">
                    <div class="org-card-bar"></div>
                    <div class="org-head">
                        ${img
                            ? `<img class="org-img" src="${esc(img)}" alt="${esc(org.nome)}">`
                            : `<div class="org-initial">${esc(iniciais(org.nome))}</div>`}
                        <div>
                            <div class="org-name">${esc(org.nome)}</div>
                            <div class="org-sub">${esc(org.subtitulo || org.nome_sistema || 'Integra')}</div>
                        </div>
                    </div>
                    ${org.tagline ? `<div class="org-tagline">${esc(org.tagline)}</div>` : ''}
                    ${badges.length ? `<div class="badges">${badges.join('')}</div>` : ''}
                    <div class="org-actions">
                        <a class="btn btn-primary btn-sm" style="background:${accent};" href="/app/${encodeURIComponent(org.slug)}/">Acessar</a>
                        ${btnToggleVis}
                    </div>
                </article>
            `;
        }).join('');

        grid.querySelectorAll('.btn-toggle-vis').forEach((btn) => {
            btn.addEventListener('click', async () => {
                const slug = btn.dataset.slug;
                const novoValor = btn.dataset.visivel !== '1';
                try {
                    await Api.request(`/api/plataforma/organizacoes/${encodeURIComponent(slug)}/`, {
                        method: 'PATCH',
                        body: { visivel_na_landing: novoValor },
                    });
                    await carregarOrganizacoes();
                } catch (err) {
                    alert(err.message);
                }
            });
        });
    }

    async function carregarConfig() {
        try {
            const cfg = await Api.requestPublic('/api/plataforma/config/');
            aplicarConfigPlataforma(cfg);
        } catch (err) {
            console.error('Erro ao carregar config da plataforma:', err);
        }
    }

    async function carregarOrganizacoes() {
        const grid = document.getElementById('org-grid');
        try {
            const auth = Api.isAuthenticated();
            const orgs = await Api.fetchAll('/api/plataforma/organizacoes/', { auth });
            renderOrganizacoes(orgs);
        } catch (err) {
            // Se houver token inválido/expirado, tenta a listagem pública
            try {
                const orgs = await Api.fetchAll('/api/plataforma/organizacoes/', { auth: false });
                renderOrganizacoes(orgs);
            } catch (errPub) {
                grid.innerHTML = `<div class="empty-state">Não foi possível carregar os subsistemas: ${esc(errPub.message)}</div>`;
            }
        }
    }

    function atualizarEstadoModal() {
        const logado = Api.isAuthenticated();
        document.getElementById('form-plat-login').classList.toggle('oculto', logado);
        document.getElementById('panel-plat-admin').classList.toggle('oculto', !logado);
    }

    function bindModal() {
        const backdrop = document.getElementById('modal-backdrop');
        const abrir = () => {
            atualizarEstadoModal();
            backdrop.classList.remove('oculto');
        };
        const fechar = () => backdrop.classList.add('oculto');

        document.getElementById('btn-gerenciar').addEventListener('click', abrir);
        document.getElementById('btn-modal-close').addEventListener('click', fechar);
        backdrop.addEventListener('click', (e) => { if (e.target === backdrop) fechar(); });

        document.querySelectorAll('.tab-btn').forEach((btn) => {
            btn.addEventListener('click', () => {
                document.querySelectorAll('.tab-btn').forEach((b) => b.classList.remove('active'));
                btn.classList.add('active');
                const tab = btn.dataset.tab;
                document.getElementById('form-nova-org').classList.toggle('oculto', tab !== 'nova-org');
                document.getElementById('form-config-plat').classList.toggle('oculto', tab !== 'config-plat');
            });
        });

        document.getElementById('form-plat-login').addEventListener('submit', async (e) => {
            e.preventDefault();
            setMsg('login-msg', '');
            try {
                await Api.login(
                    document.getElementById('plat-user').value.trim(),
                    document.getElementById('plat-pass').value,
                );
                document.getElementById('plat-pass').value = '';
                atualizarEstadoModal();
                await carregarOrganizacoes();
            } catch (err) {
                setMsg('login-msg', err.message, 'erro');
            }
        });

        document.getElementById('btn-plat-logout').addEventListener('click', async () => {
            Api.clearTokens();
            atualizarEstadoModal();
            await carregarOrganizacoes();
        });

        document.getElementById('form-nova-org').addEventListener('submit', async (e) => {
            e.preventDefault();
            setMsg('org-msg', '');
            const payload = {
                nome: document.getElementById('org-nome').value.trim(),
                preset_inicial: document.getElementById('org-preset').value,
                ordem_landing: Number(document.getElementById('org-ordem').value || 0),
                visivel_na_landing: document.getElementById('org-visivel').checked,
            };
            const slug = document.getElementById('org-slug').value.trim();
            if (slug) payload.slug = slug;

            try {
                const nova = await Api.request('/api/plataforma/organizacoes/', {
                    method: 'POST',
                    body: payload,
                });
                setMsg('org-msg', `Organização "${nova.nome}" criada (/app/${nova.slug}/).`, 'ok');
                e.target.reset();
                document.getElementById('org-visivel').checked = true;
                await carregarOrganizacoes();
            } catch (err) {
                setMsg('org-msg', err.message, 'erro');
            }
        });

        document.getElementById('form-config-plat').addEventListener('submit', async (e) => {
            e.preventDefault();
            setMsg('cfg-msg', '');
            const fd = new FormData();
            fd.append('nome_plataforma', document.getElementById('cfg-nome').value.trim());
            fd.append('subtitulo', document.getElementById('cfg-subtitulo').value.trim());
            fd.append('descricao', document.getElementById('cfg-descricao').value.trim());
            fd.append('cor_primaria', document.getElementById('cfg-cor1').value);
            fd.append('cor_secundaria', document.getElementById('cfg-cor2').value);
            fd.append('cor_destaque', document.getElementById('cfg-cor3').value);

            const logoFile = document.getElementById('cfg-logo').files[0];
            const simboloFile = document.getElementById('cfg-simbolo').files[0];
            if (logoFile) fd.append('logo', logoFile);
            if (simboloFile) fd.append('simbolo', simboloFile);

            try {
                const updated = await Api.request('/api/plataforma/config/', {
                    method: 'PATCH',
                    body: fd,
                });
                aplicarConfigPlataforma(updated);
                document.getElementById('cfg-logo').value = '';
                document.getElementById('cfg-simbolo').value = '';
                setMsg('cfg-msg', 'Identidade da landing page atualizada.', 'ok');
            } catch (err) {
                setMsg('cfg-msg', err.message, 'erro');
            }
        });
    }

    Api.onUnauthorized = () => {
        atualizarEstadoModal();
    };

    bindModal();
    carregarConfig();
    carregarOrganizacoes();
})();