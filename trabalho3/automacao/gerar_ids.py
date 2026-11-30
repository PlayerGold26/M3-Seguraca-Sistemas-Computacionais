import socket, requests, json, os

_orig = socket.getaddrinfo
socket.getaddrinfo = lambda h, *a, **k: _orig("127.0.0.1" if str(h).endswith(".localhost") else h, *a, **k)

ALVOS = [("http://broker.localhost:8080", "BROKER_ADMIN_PASSWORD", "portal", "cliente-teste"),
         ("http://idp.localhost:8081", "IDP_ADMIN_PASSWORD", "univali", "portal-broker")]

for base, var, realm, cliente in ALVOS:
    t = requests.post(f"{base}/realms/master/protocol/openid-connect/token",
                      data=dict(client_id="admin-cli", username="admin", password=os.environ[var], grant_type="password")).json()["access_token"]
    h = {"Authorization": "Bearer " + t}
    ids = {u["username"]: u["id"] for u in requests.get(f"{base}/admin/realms/{realm}/users", headers=h).json()}
    ids["_" + cliente] = requests.get(f"{base}/admin/realms/{realm}/clients", headers=h, params={"clientId": cliente}).json()[0]["id"]
    json.dump(ids, open(f"evidencias/ids_{realm}.json", "w"))
print("ok")
