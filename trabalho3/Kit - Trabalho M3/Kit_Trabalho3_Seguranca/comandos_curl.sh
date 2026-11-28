# =====================================================================
# Trabalho M3 - comandos de referencia (bash, Git Bash no Windows, WSL, macOS, Linux)
# NAO execute o arquivo inteiro de uma vez: copie bloco a bloco, conforme o roteiro.
# No PowerShell use curl.exe (e nao o alias curl) ou, melhor, abra o Git Bash.
# =====================================================================

# ---------- 0. Variaveis (ajuste os segredos copiados do console do broker)
BROKER=http://broker.localhost:8080/realms/portal/protocol/openid-connect
CLIENTE=cliente-teste
SEGREDO='COLE_O_SEGREDO_DO_cliente-teste'
API=api-notas
SEGREDO_API='COLE_O_SEGREDO_DO_api-notas'
REDIRECT=http://localhost:9999/callback
LAB="python ferramentas/oidc_lab.py"        # no Windows pode ser: py ferramentas/oidc_lab.py

# ---------- B1. Documentos de descoberta e chaves publicas
curl -s http://broker.localhost:8080/realms/portal/.well-known/openid-configuration
curl -s $BROKER/certs
curl -s http://idp.localhost:8081/realms/univali/protocol/openid-connect/certs

# ---------- B2. Authorization Code + PKCE "manual"
eval "$($LAB pkce)"                          # cria as variaveis VERIFIER e CHALLENGE
echo "$BROKER/auth?client_id=$CLIENTE&response_type=code&scope=openid%20profile%20email&redirect_uri=$REDIRECT&state=xyz123&code_challenge=$CHALLENGE&code_challenge_method=S256"
# Abra a URL impressa em uma janela anonima, clique em "Entrar com a Universidade" e faca login.
# O navegador mostrara erro de conexao em localhost:9999: e esperado. Copie o valor de code= da barra
# de endereco. O code vale por cerca de 1 minuto e so pode ser usado UMA vez.
CODE='COLE_O_CODE_AQUI'
curl -s -u "$CLIENTE:$SEGREDO" -d grant_type=authorization_code -d "code=$CODE" \
     -d "redirect_uri=$REDIRECT" -d "code_verifier=$VERIFIER" $BROKER/token > tokens.json
AT=$($LAB campo access_token < tokens.json)
RT=$($LAB campo refresh_token < tokens.json)
IDT=$($LAB campo id_token < tokens.json)
$LAB decodificar "$AT"
$LAB decodificar "$IDT"

# ---------- B3. Fluxo de dispositivo (RFC 8628): so terminal + navegador
eval "$($LAB pkce)"
curl -s -u "$CLIENTE:$SEGREDO" -d scope=openid -d "code_challenge=$CHALLENGE" \
     -d code_challenge_method=S256 $BROKER/auth/device > device.json
cat device.json                              # abra verification_uri_complete no navegador e faca login
DEVICE_CODE=$($LAB campo device_code < device.json)
curl -s -u "$CLIENTE:$SEGREDO" -d grant_type=urn:ietf:params:oauth:grant-type:device_code \
     -d "device_code=$DEVICE_CODE" -d "code_verifier=$VERIFIER" $BROKER/token
# antes do login: authorization_pending; depois: tokens

# ---------- B4. Usar e consultar o token
curl -s -H "Authorization: Bearer $AT" $BROKER/userinfo
curl -s -u "$API:$SEGREDO_API" -d "token=$AT" $BROKER/token/introspect      # a "API" pergunta ao broker
curl -s -u "$CLIENTE:$SEGREDO" -d grant_type=refresh_token -d "refresh_token=$RT" $BROKER/token

# ---------- C1. Token adulterado e alg=none
FALSO=$($LAB adulterar "$AT" '{"realm_access":{"roles":["gestor"]}}')
NONE=$($LAB forjar-none "$AT" '{"realm_access":{"roles":["gestor"]}}')
curl -s -o /dev/null -w "%{http_code}\n" -H "Authorization: Bearer $FALSO" $BROKER/userinfo
curl -s -u "$API:$SEGREDO_API" -d "token=$NONE" $BROKER/token/introspect

# ---------- C2. Reuso do authorization code (repita o B2 e depois troque o MESMO code duas vezes)
# ---------- C3. PKCE: troque um code novo com um code_verifier diferente do usado no CHALLENGE

# ---------- C5. Revogacao: encerrar a sessao no broker (logout por back-channel)
curl -s -o /dev/null -w "logout: %{http_code}\n" -u "$CLIENTE:$SEGREDO" -d "refresh_token=$RT" $BROKER/logout
curl -s -u "$API:$SEGREDO_API" -d "token=$AT" $BROKER/token/introspect
curl -s -o /dev/null -w "userinfo: %{http_code}\n" -H "Authorization: Bearer $AT" $BROKER/userinfo

# ---------- C7. Forca bruta no IdP de origem (exige o cliente teste-senha no realm univali)
IDP=http://idp.localhost:8081/realms/univali/protocol/openid-connect
for s in a1 b2 c3 d4 e5 f6; do
  curl -s -d client_id=teste-senha -d grant_type=password -d username=bruno -d "password=$s" $IDP/token; echo
done
curl -s -d client_id=teste-senha -d grant_type=password -d username=bruno -d 'password=Senha#Bruno2026' $IDP/token; echo
