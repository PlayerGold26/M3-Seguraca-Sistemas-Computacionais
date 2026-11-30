# M3 - Segurança de Sistemas Computacionais

Trabalho 3: federação de credenciais com Keycloak (OAuth 2.0 / OpenID Connect), UNIVALI 2026/2.

Equipe: Eduardo Pascotini Terra, Felipe Apio de Souza, Guilherme Valentim Pires e Lucas Bitencourt.

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `trabalho3/docker-compose.yml` | IdP de origem (`idp-univali`) e broker (`kc-portal`) usados no laboratório |
| `trabalho3/comandos_equipe.sh` | Comandos curl das partes B1 a B4, com os segredos substituídos por marcadores |
| `trabalho3/automacao/` | Scripts da Parte A (configuração via API admin) e da Parte B (fluxos e coleta de evidências) |
| `trabalho3/realms/` | Exportação parcial dos realms `univali` e `portal` (clientes, papéis e grupos) |
| `trabalho3/evidencias/` | Prints das telas de login, consentimento e console administrativo |
| `trabalho3/figuras/` | Arquitetura, diagrama de sequência e DFD |
| `trabalho3/relatorio/` | Relatório técnico (DOCX e PDF) |
| `trabalho3/Kit - Trabalho M3/` | Kit fornecido pelo professor |

## Como reproduzir

```bash
cd trabalho3
docker compose up -d
pip install -r automacao/requirements.txt
python -m playwright install chromium

export IDP_ADMIN_PASSWORD=... BROKER_ADMIN_PASSWORD=...
export SENHA_ANA=... SENHA_BRUNO=... SENHA_CARLA=...

python automacao/setup_parteA.py
python automacao/fluxos_parteB.py "Kit - Trabalho M3/Kit_Trabalho3_Seguranca"
python automacao/gerar_ids.py
python automacao/prints_admin.py http://broker.localhost:8080 BROKER_ADMIN_PASSWORD portal adm
python automacao/prints_admin.py http://idp.localhost:8081 IDP_ADMIN_PASSWORD univali idp
```

Segredos, senhas e tokens não são versionados: os arquivos gerados com esses dados ficam fora do Git (`.gitignore`).
