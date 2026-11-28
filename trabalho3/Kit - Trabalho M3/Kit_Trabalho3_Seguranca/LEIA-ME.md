# Kit do Trabalho M3: Federação de credenciais com Keycloak (testes com curl)

Segurança de Sistemas Computacionais · UNIVALI 2026/2 · Prof. Ramicés dos Santos Silva

## Conteúdo

```
kit/
├── docker-compose.yml       # IdP de origem + broker (e IdP alternativo, opcional)
├── comandos_curl.sh         # comandos de referência, bloco a bloco (NÃO execute tudo de uma vez)
└── ferramentas/
    └── oidc_lab.py          # PKCE, extração de campos JSON, decodificar/forjar/adulterar JWT
```

Não existe aplicação cliente: o **curl** faz o papel do cliente OIDC (`cliente-teste`) e da API
(`api-notas`, que consulta os tokens por introspecção). O navegador é usado só para a tela de login.

## Requisitos

- Docker Desktop (Windows/macOS) ou Docker Engine + Compose v2 (Linux).
- 8 GB de RAM (os dois Keycloaks usam cerca de 1,5 GB juntos) e 3 GB livres em disco.
- Terminal **bash**: no Windows use o **Git Bash** (já traz curl) ou o WSL. No PowerShell, use `curl.exe`.
- Python 3.8+ para `ferramentas/oidc_lab.py` (sem dependências externas).
- Chrome, Edge ou Firefox (resolvem `*.localhost` sozinhos; o curl também).

Se algum programa não resolver `idp.localhost` ou `broker.localhost`, inclua no arquivo hosts
(`C:\Windows\System32\drivers\etc\hosts` ou `/etc/hosts`):

```
127.0.0.1  idp.localhost broker.localhost mock.localhost
```

## Endereços

| Serviço | URL | Administrador |
|---|---|---|
| IdP de origem (Universidade) | http://idp.localhost:8081/admin | admin / admin-idp |
| Broker (Portal Parceiro) | http://broker.localhost:8080/admin | admin / admin-broker |
| IdP alternativo (opcional) | http://mock.localhost:8082/default/.well-known/openid-configuration | sem cadastro |

## Subir e derrubar

```bash
docker compose up -d                            # os dois Keycloaks (aguarde ~40 s)
docker compose --profile alternativo up -d      # (opcional) inclui o IdP alternativo
docker compose logs -f kc-portal                # acompanhar logs (eventos de login aparecem aqui)
docker compose down                             # parar (mantém a configuração)
docker compose down -v                          # parar e APAGAR tudo (volta ao zero)
```

## Ferramenta oidc_lab.py

```bash
python ferramentas/oidc_lab.py pkce                         # gera VERIFIER e CHALLENGE
eval "$(python ferramentas/oidc_lab.py pkce)"               # ... já como variáveis do bash
curl ... | python ferramentas/oidc_lab.py campo access_token
python ferramentas/oidc_lab.py decodificar "<token>"
python ferramentas/oidc_lab.py forjar-none "<token>" '{"realm_access":{"roles":["gestor"]}}'
python ferramentas/oidc_lab.py adulterar   "<token>" '{"matricula":"2026002"}'
```

## Dicas

- O authorization code vale cerca de **1 minuto** e só pode ser usado **uma vez**.
- Use janela anônima para cada novo login (ou troque de usuário com logout), para não reaproveitar sessão.
- Nunca coloque segredos de cliente no Git nem no relatório sem mascarar.

## Conduta

Ambiente exclusivamente local. Não aponte as técnicas do roteiro para sistemas de terceiros.

Versões testadas pelo professor em 23/11/2026: Keycloak 26.8.2, curl 8, Python 3.12, mock-oauth2-server 2.1.10.
