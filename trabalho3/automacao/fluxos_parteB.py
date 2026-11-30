import socket, requests, json, subprocess, sys, os, time, re, datetime
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright

_orig = socket.getaddrinfo
socket.getaddrinfo = lambda h, *a, **k: _orig("127.0.0.1" if str(h).endswith(".localhost") else h, *a, **k)

KIT = sys.argv[1]
EV = "evidencias"; os.makedirs(EV, exist_ok=True)
LAB = [sys.executable, os.path.join(KIT, "ferramentas", "oidc_lab.py")]
BRK = "http://broker.localhost:8080"
BROKER = f"{BRK}/realms/portal/protocol/openid-connect"
CLIENTE, API, REDIRECT = "cliente-teste", "api-notas", "http://localhost:9999/callback"
sec = json.load(open("segredos.json")); SEG, SEG_API = sec["cliente-teste"], sec["api-notas"]
PW = {u: os.environ["SENHA_" + u.upper()] for u in ("ana", "bruno", "carla")}
LOG = open(f"{EV}/log.txt", "a", encoding="utf8")

def log(m):
    line = f"[{datetime.datetime.now():%d/%m/%Y %H:%M:%S}] {m}"; print(line); LOG.write(line + "\n"); LOG.flush()

def save(name, data):
    with open(f"{EV}/{name}", "w", encoding="utf8") as f:
        f.write(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, indent=2))

def lab(*a):
    return subprocess.run(LAB + list(a), capture_output=True, text=True, encoding="utf8").stdout

def pkce():
    out = lab("pkce"); return dict(re.findall(r"(\w+)=(\S+)", out))

def stamp(page, title):
    page.evaluate("""t => { const d=document.createElement('div'); d.id='__ev';
      d.style='position:fixed;bottom:0;right:0;z-index:99999;background:#222;color:#fff;font:12px monospace;padding:4px 8px';
      d.textContent=t+'  |  '+new Date().toLocaleString('pt-BR'); document.body.appendChild(d);}""", title)

def shot(page, name, title):
    try: stamp(page, title)
    except Exception: pass
    page.screenshot(path=f"{EV}/{name}.png", full_page=False)

def login_federado(page, user, prefix=None):
    if prefix: shot(page, f"{prefix}_1_broker_login", "broker: tela de login (realm portal)")
    page.click("text=Entrar com a Universidade")
    page.wait_for_selector("#username")
    if prefix: shot(page, f"{prefix}_2_idp_login", "IdP univali: login do usuário " + user)
    page.fill("#username", user); page.fill("#password", PW[user])
    page.click("#kc-login")

with sync_playwright() as p:
    br = p.chromium.launch()

    log("B1 discovery e JWKS")
    save("b1_discovery_broker.json", requests.get(f"{BRK}/realms/portal/.well-known/openid-configuration").json())
    save("b1_jwks_broker.json", requests.get(f"{BROKER}/certs").json())
    save("b1_jwks_idp.json", requests.get("http://idp.localhost:8081/realms/univali/protocol/openid-connect/certs").json())

    tokens = {}
    for u in ("ana", "carla", "bruno"):
        log(f"B2 Authorization Code + PKCE para {u}")
        pk = pkce(); save(f"b2_{u}_pkce.txt", f"VERIFIER={pk['VERIFIER']}\nCHALLENGE={pk['CHALLENGE']}\n")
        url = (f"{BROKER}/auth?client_id={CLIENTE}&response_type=code&scope=openid%20profile%20email"
               f"&redirect_uri={REDIRECT}&state=xyz123&code_challenge={pk['CHALLENGE']}&code_challenge_method=S256")
        save(f"b2_{u}_url.txt", url)
        ctx = br.new_context(viewport={"width": 1280, "height": 800},
                             record_har_path=f"{EV}/b2_{u}_network.har" if u == "ana" else None)
        page = ctx.new_page()
        reqs = []
        page.on("response", lambda r: reqs.append(f"{r.request.method} {r.url} -> {r.status} {r.headers.get('location','')}"))
        page.goto(url)
        login_federado(page, u, prefix=f"b2_{u}")
        final = None
        for _ in range(50):
            if page.url.startswith(REDIRECT): final = page.url; break
            time.sleep(0.2)
        if not final:
            for line in reversed(reqs):
                m = re.search(r"(http://localhost:9999/callback\?\S+)", line)
                if m: final = m.group(1); break
        save(f"b2_{u}_network.txt", "\n".join(reqs))
        save(f"b2_{u}_callback_url.txt", final or "")
        if u == "ana":
            try: shot(page, "b2_ana_3_callback", "callback: " + final)
            except Exception: pass
        code = parse_qs(urlparse(final).query)["code"][0]
        r = requests.post(f"{BROKER}/token", auth=(CLIENTE, SEG), data=dict(grant_type="authorization_code", code=code,
                          redirect_uri=REDIRECT, code_verifier=pk["VERIFIER"])).json()
        save(f"b2_{u}_tokens.json", r)
        tokens[u] = r
        save(f"b2_{u}_AT_decodificado.txt", lab("decodificar", r["access_token"]))
        save(f"b2_{u}_IDT_decodificado.txt", lab("decodificar", r["id_token"]))
        log(f"tokens de {u} ok")
        if u == "ana":
            AT, RT = r["access_token"], r["refresh_token"]
            log("B4 userinfo, introspecção, refresh")
            save("b4_userinfo.json", requests.get(f"{BROKER}/userinfo", headers={"Authorization": "Bearer " + AT}).json())
            save("b4_introspect.json", requests.post(f"{BROKER}/token/introspect", auth=(API, SEG_API), data={"token": AT}).json())
            save("b4_refresh.json", requests.post(f"{BROKER}/token", auth=(CLIENTE, SEG), data=dict(grant_type="refresh_token", refresh_token=RT)).json())
        ctx.close()

    log("B3 fluxo de dispositivo")
    pk = pkce()
    dev = requests.post(f"{BROKER}/auth/device", auth=(CLIENTE, SEG), data=dict(scope="openid", code_challenge=pk["CHALLENGE"], code_challenge_method="S256")).json()
    save("b3_device.json", dev)
    poll = lambda: requests.post(f"{BROKER}/token", auth=(CLIENTE, SEG), data={"grant_type": "urn:ietf:params:oauth:grant-type:device_code",
                                 "device_code": dev["device_code"], "code_verifier": pk["VERIFIER"]}).json()
    save("b3_pending.json", poll())
    ctx = br.new_context(viewport={"width": 1280, "height": 800}); page = ctx.new_page()
    page.goto(dev["verification_uri_complete"])
    shot(page, "b3_1_verificacao", "verification_uri_complete")
    if page.query_selector("text=Entrar com a Universidade") is None:
        page.click("input[type=submit], button[type=submit]")
    login_federado(page, "ana", prefix="b3")
    page.wait_for_selector("text=Grant Access", timeout=15000)
    shot(page, "b3_4_consentimento", "tela de consentimento")
    page.click("#kc-login")
    time.sleep(1.5)
    shot(page, "b3_5_concluido", "dispositivo autorizado")
    time.sleep(dev.get("interval", 5))
    save("b3_tokens.json", poll()); ctx.close()

    log("prints do console admin do broker")
    adm_tok = requests.post(f"{BRK}/realms/master/protocol/openid-connect/token", data=dict(client_id="admin-cli", username="admin", password=os.environ["BROKER_ADMIN_PASSWORD"], grant_type="password")).json()["access_token"]
    H = {"Authorization": "Bearer " + adm_tok}; A = f"{BRK}/admin/realms/portal"
    users = {u["username"]: u["id"] for u in requests.get(f"{A}/users", headers=H).json()}
    links = {u: {"links": requests.get(f"{A}/users/{i}/federated-identity", headers=H).json(),
                 "credentials": requests.get(f"{A}/users/{i}/credentials", headers=H).json(),
                 "realm_roles": [r["name"] for r in requests.get(f"{A}/users/{i}/role-mappings/realm/composite", headers=H).json()]} for u, i in users.items()}
    save("adm_usuarios_links_credenciais.json", links)
    realm = requests.get(A, headers=H).json()
    save("adm_tempos.json", {k: realm.get(k) for k in ["accessCodeLifespan", "accessTokenLifespan", "ssoSessionIdleTimeout", "ssoSessionMaxLifespan", "eventsEnabled", "adminEventsEnabled"]})
    save("adm_events.json", requests.get(f"{A}/events", headers=H, params={"max": 100}).json())
    save("export_portal.json", requests.post(f"{A}/partial-export", headers=H, params={"exportClients": "true", "exportGroupsAndRoles": "true"}).json())
    itok = requests.post("http://idp.localhost:8081/realms/master/protocol/openid-connect/token", data=dict(client_id="admin-cli", username="admin", password=os.environ["IDP_ADMIN_PASSWORD"], grant_type="password")).json()["access_token"]
    save("export_univali.json", requests.post("http://idp.localhost:8081/admin/realms/univali/partial-export", headers={"Authorization": "Bearer " + itok}, params={"exportClients": "true", "exportGroupsAndRoles": "true"}).json())

    ctx = br.new_context(viewport={"width": 1440, "height": 900}); page = ctx.new_page()
    page.goto(f"{BRK}/admin/master/console/")
    page.fill("#username", "admin"); page.fill("#password", os.environ["BROKER_ADMIN_PASSWORD"]); page.click("#kc-login")
    page.wait_for_load_state("networkidle")
    C = f"{BRK}/admin/master/console/#/portal"
    pages = [("adm_1_users", f"{C}/users", "Users (contas criadas pelo first broker login)"),
             ("adm_2_carla_roles", f"{C}/users/{users['carla']}/role-mapping", "carla: role mapping (gestor)"),
             ("adm_3_bruno_roles", f"{C}/users/{users['bruno']}/role-mapping", "bruno: role mapping (sem gestor)"),
             ("adm_4_ana_idp_links", f"{C}/users/{users['ana']}/identity-provider-links", "ana: identity provider links"),
             ("adm_5_ana_credentials", f"{C}/users/{users['ana']}/credentials", "ana: nenhuma senha no broker"),
             ("adm_6_tokens", f"{C}/realm-settings/tokens", "Realm settings > Tokens"),
             ("adm_7_sessions", f"{C}/realm-settings/sessions", "Realm settings > Sessions"),
             ("adm_8_events", f"{C}/realm-settings/events", "Realm settings > Events (habilitados)"),
             ("adm_9_user_events", f"{C}/events", "Events > User events (logins federados)")]
    for name, url, title in pages:
        page.goto(url); page.wait_for_load_state("networkidle"); time.sleep(2.5)
        shot(page, name, title)
    ctx.close(); br.close()
log("FIM")
