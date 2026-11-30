import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Ellipse, Rectangle
import sys, os
OUT = sys.argv[1]
BLUE, GREEN, ORANGE, GRAY = "#dbe8f7", "#dff0d8", "#fbe5cc", "#eeeeee"

def box(ax, x, y, w, h, txt, fc, fs=9, style="round,pad=0.02"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=style, fc=fc, ec="#333", lw=1.2))
    ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=fs)

def arrow(ax, x1, y1, x2, y2, txt="", fs=7.5, both=False, off=(0, 0.12), color="#222", ls="-"):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="<->" if both else "->", lw=1.1, color=color, ls=ls))
    if txt:
        ax.text((x1 + x2) / 2 + off[0], (y1 + y2) / 2 + off[1], txt, ha="center", va="bottom", fontsize=fs,
                bbox=dict(fc="white", ec="none", pad=0.5))

def boundary(ax, x, y, w, h, label, color):
    ax.add_patch(Rectangle((x, y), w, h, fill=False, ec=color, lw=1.6, ls="--"))
    ax.text(x + 0.1, y + h - 0.1, label, ha="left", va="top", fontsize=8.5, color=color, fontweight="bold")

fig, ax = plt.subplots(figsize=(11, 5.6))
ax.set_xlim(0, 11); ax.set_ylim(0, 5.6); ax.axis("off")
boundary(ax, 0.2, 0.3, 3.0, 5.0, "Máquina da equipe (host)", "#666")
box(ax, 0.6, 3.4, 2.2, 1.0, "Navegador\n(tela de login)", GRAY)
box(ax, 0.6, 1.0, 2.2, 1.2, "Terminal\ncurl + oidc_lab.py\n(cliente OIDC / API)", GRAY)
boundary(ax, 3.8, 0.3, 7.0, 5.0, "TB1 – Rede Docker do laboratório", "#1f5fa8")
boundary(ax, 7.6, 0.7, 3.0, 4.2, "TB2 – Domínio da Universidade", "#2e7d32")
box(ax, 4.3, 2.2, 2.6, 1.6, "kc-portal (broker)\nbroker.localhost:8080\nrealm portal\nclientes: cliente-teste,\napi-notas", BLUE, 8.5)
box(ax, 7.9, 2.2, 2.5, 1.6, "idp-univali (IdP)\nidp.localhost:8081\nrealm univali\ncliente: portal-broker\nusuários ana/bruno/carla", GREEN, 8.5)
arrow(ax, 2.8, 3.9, 4.3, 3.5, "/auth, login", both=True)
arrow(ax, 2.8, 1.6, 4.3, 2.5, "/token, /userinfo,\n/introspect", both=True, off=(0, -0.05))
arrow(ax, 2.8, 4.25, 7.9, 3.85, "login no IdP (redirect)", both=True, off=(0.6, 0.15))
arrow(ax, 6.9, 2.6, 7.9, 2.6, "back-channel\n/token + JWKS", both=True, off=(0, -0.75))
ax.text(5.5, 0.55, "start-dev, HTTP sem TLS (apenas laboratório)", ha="center", fontsize=8, style="italic")
plt.tight_layout(); plt.savefig(os.path.join(OUT, "fig1_arquitetura.png"), dpi=200); plt.close()

actors = ["Terminal\n(curl)", "Navegador", "Broker\n(kc-portal)", "IdP\n(idp-univali)"]
xs = [1, 3.4, 5.8, 8.2]
msgs = [
    (0, 0, "1. oidc_lab.py pkce → code_verifier + code_challenge (S256)"),
    (0, 1, "2. abre URL /auth (client_id, redirect_uri, state, code_challenge)"),
    (1, 2, "3. GET /realms/portal/.../auth"),
    (2, 1, "4. tela de login: \"Entrar com a Universidade\""),
    (1, 3, "5. GET /realms/univali/.../auth (cliente portal-broker, PKCE)"),
    (1, 3, "6. POST login-actions (usuário + senha)"),
    (3, 1, "7. 302 → /broker/univali/endpoint?code&state"),
    (1, 2, "8. GET /broker/univali/endpoint?code"),
    (2, 3, "9. back-channel: POST /token (code + segredo + verifier)"),
    (3, 2, "10. tokens do IdP (assinados pelo IdP)"),
    (2, 2, "11. valida assinatura (JWKS), mappers, first broker login, papéis"),
    (2, 1, "12. 302 → localhost:9999/callback?code&state"),
    (1, 0, "13. code copiado da barra de endereço"),
    (0, 2, "14. POST /token (code + code_verifier + segredo cliente-teste)"),
    (2, 0, "15. access/ID/refresh token emitidos e assinados pelo broker"),
]
H = len(msgs) * 0.55 + 1.6
fig, ax = plt.subplots(figsize=(10.5, H))
ax.set_xlim(0, 9.4); ax.set_ylim(0, H); ax.axis("off")
top = H - 0.4
for x, a in zip(xs, actors):
    box(ax, x - 0.7, top - 0.75, 1.4, 0.7, a, BLUE if "Broker" in a else GREEN if "IdP" in a else GRAY, 8.5)
    ax.plot([x, x], [0.2, top - 0.75], color="#999", ls="--", lw=0.9)
y = top - 1.2
for a, b, t in msgs:
    if a == b:
        ax.annotate("", xy=(xs[a] + 0.05, y - 0.2), xytext=(xs[a] + 0.05, y),
                    arrowprops=dict(arrowstyle="->", connectionstyle="arc3,rad=-1.2", lw=1))
        ax.text(xs[a] + 0.35, y - 0.1, t, fontsize=7.5, va="center")
    else:
        dashed = t.startswith(("4.", "7.", "10.", "12.", "15."))
        ax.annotate("", xy=(xs[b], y), xytext=(xs[a], y),
                    arrowprops=dict(arrowstyle="->", lw=1.1, ls="--" if dashed else "-"))
        lo = min(xs[a], xs[b])
        ax.text(lo + 0.1, y + 0.05, t, fontsize=7.5, va="bottom")
    y -= 0.55
plt.tight_layout(); plt.savefig(os.path.join(OUT, "fig2_sequencia.png"), dpi=200); plt.close()

fig, ax = plt.subplots(figsize=(11, 6.2))
ax.set_xlim(0, 11); ax.set_ylim(-0.3, 6.2); ax.axis("off")

def proc(x, y, t):
    ax.add_patch(Ellipse((x, y), 2.1, 1.0, fc=BLUE, ec="#333", lw=1.2))
    ax.text(x, y, t, ha="center", va="center", fontsize=8.5)

def store(x, y, t):
    ax.plot([x - 1.1, x + 1.1], [y + 0.3, y + 0.3], color="#333", lw=1.2)
    ax.plot([x - 1.1, x + 1.1], [y - 0.3, y - 0.3], color="#333", lw=1.2)
    ax.add_patch(Rectangle((x - 1.1, y - 0.3), 2.2, 0.6, fc=ORANGE, ec="none"))
    ax.text(x, y, t, ha="center", va="center", fontsize=8)

box(ax, 0.2, 4.6, 1.6, 0.8, "E1 Usuário", GRAY, style="square,pad=0.02")
box(ax, 0.2, 2.6, 1.6, 0.8, "E2 Navegador", GRAY, style="square,pad=0.02")
boundary(ax, 2.5, 0.2, 8.3, 5.8, "TB1 – Rede Docker (servidores)", "#1f5fa8")
boundary(ax, 7.6, 0.4, 3.0, 5.0, "TB2 – Domínio da Universidade", "#2e7d32")
proc(3.8, 4.9, "P1 Cliente\n(curl / cliente-teste)")
proc(5.4, 3.0, "P2 Broker\n(kc-portal)")
proc(9.1, 3.6, "P3 IdP\n(idp-univali)")
proc(3.6, 1.2, "P4 API\n(api-notas)")
store(6.3, 0.9, "D1 Usuários/sessões broker")
store(9.1, 1.4, "D2 Usuários/credenciais IdP")
arrow(ax, 1.8, 5.0, 2.8, 4.95, "comandos", fs=7)
arrow(ax, 1.0, 4.6, 1.0, 3.4, "senha", fs=7, off=(0.35, -0.1))
arrow(ax, 1.8, 3.0, 4.35, 3.0, "/auth, redirects", both=True, fs=7)
arrow(ax, 1.8, 3.25, 8.05, 3.75, "login (senha) / code", both=True, fs=7, off=(1.2, 0.15))
arrow(ax, 4.2, 4.45, 5.0, 3.5, "code+verifier\n→ tokens", both=True, fs=7, off=(-0.6, 0))
arrow(ax, 6.45, 3.2, 8.05, 3.45, "back-channel\ncode → tokens IdP", both=True, fs=7, off=(0, -0.75))
arrow(ax, 3.8, 1.7, 4.9, 2.6, "introspecção", both=True, fs=7, off=(-0.65, 0))
arrow(ax, 5.8, 2.55, 6.3, 1.2, "contas/sessões", both=True, fs=7, off=(0.65, 0))
arrow(ax, 9.1, 3.1, 9.1, 1.7, "credenciais", both=True, fs=7, off=(0.55, 0))
ax.text(0.2, -0.15, "Fronteira navegador (não confiável) ↔ servidores = borda de TB1", fontsize=7.5, style="italic")
plt.tight_layout(); plt.savefig(os.path.join(OUT, "fig3_dfd.png"), dpi=200); plt.close()
print("ok")
