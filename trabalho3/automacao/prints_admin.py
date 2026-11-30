import json, time, sys, os
from playwright.sync_api import sync_playwright

EV = "evidencias"
BASE = sys.argv[1]
PASS = os.environ[sys.argv[2]]
REALM = sys.argv[3]
PREFIX = sys.argv[4]
users = {k: v for k, v in json.load(open(f"{EV}/ids_{REALM}.json")).items()}
C = f"{BASE}/admin/master/console/#/{REALM}"

telas = {
    "portal": [
        ("1_users", f"{C}/users", "Users (contas criadas pelo first broker login)", None),
        ("2_carla_roles", f"{C}/users/{users.get('carla')}/role-mapping", "carla: role mapping (gestor)", None),
        ("3_bruno_roles", f"{C}/users/{users.get('bruno')}/role-mapping", "bruno: role mapping (sem gestor)", None),
        ("4_ana_idp_links", f"{C}/users/{users.get('ana')}/identity-provider-links", "ana: identity provider links", None),
        ("5_ana_credentials", f"{C}/users/{users.get('ana')}/credentials", "ana: nenhuma senha no broker", None),
        ("6_tokens", f"{C}/realm-settings/tokens", "Realm settings > Tokens", None),
        ("7_sessions", f"{C}/realm-settings/sessions", "Realm settings > Sessions", None),
        ("8_events_config", f"{C}/realm-settings/user-events-settings", "Realm settings > Events", None),
        ("9_user_events", f"{C}/events", "Events > User events", None),
        ("10_idp_univali", f"{C}/identity-providers/oidc/univali/settings", "Identity provider univali", None),
        ("11_idp_mappers", f"{C}/identity-providers/oidc/univali/mappers", "Mappers do provedor univali", None),
        ("12_cliente_teste_mappers", f"{C}/clients/{users.get('_cliente-teste')}/clientScopes/dedicated", "cliente-teste-dedicated: mappers", None),
    ],
    "univali": [
        ("1_users", f"{C}/users", "IdP univali: usuários", None),
        ("2_carla_attrs", f"{C}/users/{users.get('carla')}/attributes", "carla: atributos matricula/vinculo", None),
        ("3_portal_broker", f"{C}/clients/{users.get('_portal-broker')}/settings", "cliente portal-broker", None),
    ],
}[REALM]

def stamp(page, title):
    page.evaluate("""t => { document.querySelectorAll('#__ev').forEach(e=>e.remove()); const d=document.createElement('div'); d.id='__ev';
      d.style='position:fixed;bottom:0;right:0;z-index:99999;background:#222;color:#fff;font:12px monospace;padding:4px 8px';
      d.textContent=t+'  |  '+new Date().toLocaleString('pt-BR'); document.body.appendChild(d);}""", title)

with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    page.goto(f"{BASE}/admin/master/console/")
    page.fill("#username", "admin"); page.fill("#password", PASS); page.click("#kc-login")
    page.wait_for_load_state("networkidle"); time.sleep(3)
    for name, url, title, _ in telas:
        pg = ctx.new_page()
        pg.goto(url); pg.wait_for_load_state("networkidle"); time.sleep(4)
        stamp(pg, title)
        pg.screenshot(path=f"{EV}/{PREFIX}_{name}.png")
        pg.close()
    br.close()
print("ok")
