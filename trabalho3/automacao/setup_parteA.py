import socket, requests, json, sys, os

_orig = socket.getaddrinfo
socket.getaddrinfo = lambda h, *a, **k: _orig("127.0.0.1" if str(h).endswith(".localhost") else h, *a, **k)

IDP = "http://idp.localhost:8081"
BRK = "http://broker.localhost:8080"

def admin(base, pw):
    t = requests.post(f"{base}/realms/master/protocol/openid-connect/token",
                      data=dict(client_id="admin-cli", username="admin", password=pw, grant_type="password")).json()["access_token"]
    s = requests.Session(); s.headers["Authorization"] = "Bearer " + t
    return s

def ok(r, *allow):
    if r.status_code >= 300 and r.status_code not in allow:
        sys.exit(f"{r.request.method} {r.url} -> {r.status_code} {r.text}")
    return r

def client_uuid(s, base, realm, cid):
    return s.get(f"{base}/admin/realms/{realm}/clients", params={"clientId": cid}).json()[0]["id"]

def unmanaged(s, base, realm):
    up = s.get(f"{base}/admin/realms/{realm}/users/profile").json()
    up["unmanagedAttributePolicy"] = "ENABLED"
    ok(s.put(f"{base}/admin/realms/{realm}/users/profile", json=up))

def attr_mapper(name, claim, introspection=False):
    cfg = {"user.attribute": claim, "claim.name": claim, "jsonType.label": "String",
           "id.token.claim": "true", "access.token.claim": "true", "userinfo.token.claim": "true"}
    if introspection: cfg["introspection.token.claim"] = "true"
    return {"name": name, "protocol": "openid-connect", "protocolMapper": "oidc-usermodel-attribute-mapper", "config": cfg}

s = admin(IDP, os.environ["IDP_ADMIN_PASSWORD"])
ok(s.post(f"{IDP}/admin/realms", json={"realm": "univali", "enabled": True, "displayName": "Universidade (IdP de origem)"}), 409)
unmanaged(s, IDP, "univali")
users = [("ana", "Ana", "Aluna", "2026001", "discente", os.environ["SENHA_ANA"]),
         ("bruno", "Bruno", "Bolsista", "2026002", "discente", os.environ["SENHA_BRUNO"]),
         ("carla", "Carla", "Docente", "9000001", "docente", os.environ["SENHA_CARLA"])]
for u, fn, ln, mat, vin, pw in users:
    ok(s.post(f"{IDP}/admin/realms/univali/users", json={
        "username": u, "firstName": fn, "lastName": ln, "email": f"{u}@univali.lab", "emailVerified": True, "enabled": True,
        "attributes": {"matricula": [mat], "vinculo": [vin]},
        "credentials": [{"type": "password", "value": pw, "temporary": False}]}), 409)
ok(s.post(f"{IDP}/admin/realms/univali/clients", json={
    "clientId": "portal-broker", "protocol": "openid-connect", "publicClient": False,
    "standardFlowEnabled": True, "directAccessGrantsEnabled": False, "implicitFlowEnabled": False,
    "redirectUris": [f"{BRK}/realms/portal/broker/univali/endpoint"],
    "attributes": {"pkce.code.challenge.method": "S256"},
    "protocolMappers": [attr_mapper("matricula", "matricula"), attr_mapper("vinculo", "vinculo")]}), 409)
pb = client_uuid(s, IDP, "univali", "portal-broker")
secret_pb = s.get(f"{IDP}/admin/realms/univali/clients/{pb}/client-secret").json()["value"]
print("A1/A2 ok")

b = admin(BRK, os.environ["BROKER_ADMIN_PASSWORD"])
ok(b.post(f"{BRK}/admin/realms", json={"realm": "portal", "enabled": True, "displayName": "Portal Parceiro (broker)"}), 409)
unmanaged(b, BRK, "portal")
for r in ("usuario", "gestor"):
    ok(b.post(f"{BRK}/admin/realms/portal/roles", json={"name": r}), 409)
dr = b.get(f"{BRK}/admin/realms/portal/roles/default-roles-portal").json()
usuario = b.get(f"{BRK}/admin/realms/portal/roles/usuario").json()
ok(b.post(f"{BRK}/admin/realms/portal/roles-by-id/{dr['id']}/composites", json=[usuario]))
print("A3 ok")

disc = requests.get(f"{IDP}/realms/univali/.well-known/openid-configuration").json()
ok(b.post(f"{BRK}/admin/realms/portal/identity-provider/instances", json={
    "alias": "univali", "displayName": "Entrar com a Universidade", "providerId": "oidc", "enabled": True,
    "trustEmail": False, "storeToken": False,
    "config": {"issuer": disc["issuer"], "authorizationUrl": disc["authorization_endpoint"], "tokenUrl": disc["token_endpoint"],
               "userInfoUrl": disc["userinfo_endpoint"], "logoutUrl": disc["end_session_endpoint"], "jwksUrl": disc["jwks_uri"],
               "metadataDescriptorUrl": f"{IDP}/realms/univali/.well-known/openid-configuration",
               "clientAuthMethod": "client_secret_post", "clientId": "portal-broker", "clientSecret": secret_pb,
               "pkceEnabled": "true", "pkceMethod": "S256", "validateSignature": "true", "useJwksUrl": "true",
               "defaultScope": "openid profile email", "syncMode": "FORCE"}}), 409)
IP = f"{BRK}/admin/realms/portal/identity-provider/instances/univali/mappers"
for m in [
    {"name": "importa-matricula", "identityProviderMapper": "oidc-user-attribute-idp-mapper", "config": {"claim": "matricula", "user.attribute": "matricula", "syncMode": "INHERIT"}},
    {"name": "importa-vinculo", "identityProviderMapper": "oidc-user-attribute-idp-mapper", "config": {"claim": "vinculo", "user.attribute": "vinculo", "syncMode": "INHERIT"}},
    {"name": "docente-vira-gestor", "identityProviderMapper": "oidc-role-idp-mapper", "config": {"claim": "vinculo", "claim.value": "docente", "role": "gestor", "syncMode": "INHERIT"}},
]:
    m["identityProviderAlias"] = "univali"
    ok(b.post(IP, json=m), 409)
print("A4/A5 ok")

ok(b.post(f"{BRK}/admin/realms/portal/clients", json={
    "clientId": "cliente-teste", "protocol": "openid-connect", "publicClient": False,
    "standardFlowEnabled": True, "directAccessGrantsEnabled": False,
    "redirectUris": ["http://localhost:9999/callback"],
    "attributes": {"pkce.code.challenge.method": "S256", "oauth2.device.authorization.grant.enabled": "true"},
    "protocolMappers": [
        attr_mapper("matricula", "matricula", introspection=True),
        {"name": "audiencia-api-notas", "protocol": "openid-connect", "protocolMapper": "oidc-audience-mapper",
         "config": {"included.client.audience": "api-notas", "access.token.claim": "true", "introspection.token.claim": "true", "id.token.claim": "false"}},
        {"name": "origem-da-credencial", "protocol": "openid-connect", "protocolMapper": "oidc-usersessionmodel-note-mapper",
         "config": {"user.session.note": "identity_provider", "claim.name": "identity_provider", "jsonType.label": "String",
                    "id.token.claim": "true", "access.token.claim": "true", "userinfo.token.claim": "true", "introspection.token.claim": "true"}}]}), 409)
ok(b.post(f"{BRK}/admin/realms/portal/clients", json={
    "clientId": "api-notas", "protocol": "openid-connect", "publicClient": False,
    "standardFlowEnabled": False, "directAccessGrantsEnabled": False, "serviceAccountsEnabled": False, "implicitFlowEnabled": False}), 409)

rep = b.get(f"{BRK}/admin/realms/portal").json()
rep.update(eventsEnabled=True, adminEventsEnabled=True, adminEventsDetailsEnabled=True)
ok(b.put(f"{BRK}/admin/realms/portal", json=rep))
sec = {c: b.get(f"{BRK}/admin/realms/portal/clients/{client_uuid(b, BRK, 'portal', c)}/client-secret").json()["value"]
       for c in ("cliente-teste", "api-notas")}
json.dump(sec, open("segredos.json", "w"))
print("A6 + Events ok; segredos em segredos.json")
