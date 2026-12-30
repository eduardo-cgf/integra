const TOKEN_ACCESS_KEY = 'integra_access_token';
const TOKEN_REFRESH_KEY = 'integra_refresh_token';

const Api = {
    onUnauthorized: () => {},

    getAccessToken() {
        return localStorage.getItem(TOKEN_ACCESS_KEY);
    },

    isAuthenticated() {
        return Boolean(this.getAccessToken());
    },

    setTokens(access, refresh) {
        if (access) localStorage.setItem(TOKEN_ACCESS_KEY, access);
        if (refresh) localStorage.setItem(TOKEN_REFRESH_KEY, refresh);
    },

    clearTokens() {
        localStorage.removeItem(TOKEN_ACCESS_KEY);
        localStorage.removeItem(TOKEN_REFRESH_KEY);
    },

    getOrgSlug() {
        if (window.INTEGRA_ORG_SLUG) return window.INTEGRA_ORG_SLUG;
        const match = window.location.pathname.match(/^\/app\/([^/]+)\/?/);
        return match ? decodeURIComponent(match[1]) : null;
    },

    orgUrl(path) {
        const clean = path.startsWith('/') ? path : `/${path}`;
        const slug = this.getOrgSlug();
        if (!slug) {
            throw new Error('Organização ativa não identificada na URL.');
        }
        return `/api/org/${encodeURIComponent(slug)}${clean}`;
    },

    resolvePath(path) {
        if (typeof path !== 'string') return path;
        if (
            /^https?:\/\//i.test(path) ||
            path.startsWith('/api/org/') ||
            path.startsWith('/api/plataforma/') ||
            path.startsWith('/api/token/')
        ) {
            return path;
        }
        const slug = this.getOrgSlug();
        if (
            slug &&
            /^\/api\/(setores|atividades|integrantes|eventos|abas|cargos|usuarios|config|me)(\/|\?|$)/.test(path)
        ) {
            return `/api/org/${encodeURIComponent(slug)}${path.slice(4)}`;
        }
        return path;
    },

    async login(username, password) {
        const resp = await fetch('/api/token/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password }),
        });

        if (!resp.ok) {
            throw new Error('Usuário ou senha inválidos.');
        }

        const data = await resp.json();
        this.setTokens(data.access, data.refresh);
        return data;
    },

    async tryRefresh() {
        const refresh = localStorage.getItem(TOKEN_REFRESH_KEY);
        if (!refresh) return false;

        const resp = await fetch('/api/token/refresh/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ refresh }),
        });

        if (!resp.ok) return false;

        const data = await resp.json();
        this.setTokens(data.access, data.refresh || refresh);
        return true;
    },

    formatError(data, fallbackStatus) {
        if (!data) return `Erro na requisição (${fallbackStatus}).`;
        if (typeof data === 'string') return data;
        if (data.detail) return data.detail;

        return Object.entries(data)
            .map(([campo, msg]) => {
                const texto = Array.isArray(msg) ? msg.join(' ') : String(msg);
                return campo === 'non_field_errors' ? texto : `${campo}: ${texto}`;
            })
            .join(' | ');
    },

    async requestPublic(path, options = {}) {
        const headers = { ...(options.headers || {}) };
        const fetchOpts = { ...options, headers };
        if (
            options.body &&
            typeof options.body !== 'string' &&
            !(options.body instanceof FormData)
        ) {
            headers['Content-Type'] = 'application/json';
            fetchOpts.body = JSON.stringify(options.body);
        }

        const resp = await fetch(this.resolvePath(path), fetchOpts);
        if (resp.status === 204) return null;

        const data = await resp.json().catch(() => null);
        if (!resp.ok) {
            throw new Error(this.formatError(data, resp.status));
        }
        return data;
    },

    async request(path, options = {}, _retried = false) {
        const headers = { ...(options.headers || {}) };
        const token = this.getAccessToken();
        if (token) headers['Authorization'] = `Bearer ${token}`;

        const fetchOpts = { ...options, headers };
        if (
            options.body &&
            typeof options.body !== 'string' &&
            !(options.body instanceof FormData)
        ) {
            headers['Content-Type'] = 'application/json';
            fetchOpts.body = JSON.stringify(options.body);
        }

        const resp = await fetch(this.resolvePath(path), fetchOpts);

        if (resp.status === 401 && !_retried) {
            const refreshed = await this.tryRefresh();
            if (refreshed) {
                return this.request(path, options, true);
            }
            this.clearTokens();
            this.onUnauthorized();
            throw new Error('Sessão expirada. Faça login novamente.');
        }

        if (resp.status === 204) return null;

        const data = await resp.json().catch(() => null);
        if (!resp.ok) {
            throw new Error(this.formatError(data, resp.status));
        }

        return data;
    },

    async fetchAll(path, { auth = true } = {}) {
        let items = [];
        let nextUrl = path;

        while (nextUrl) {
            const data = auth
                ? await this.request(nextUrl)
                : await this.requestPublic(nextUrl);

            if (Array.isArray(data)) {
                items = items.concat(data);
                nextUrl = null;
            } else {
                items = items.concat(data.results || []);
                if (data.next) {
                    const parsed = new URL(data.next, window.location.origin);
                    nextUrl = parsed.pathname + parsed.search;
                } else {
                    nextUrl = null;
                }
            }
        }
        return items;
    },
};