BROKER=http://broker.localhost:8080/realms/portal/protocol/openid-connect
CLIENTE=cliente-teste
SEGREDO='<SEGREDO_CLIENTE_TESTE>'
API=api-notas
SEGREDO_API='<SEGREDO_API_NOTAS>'
REDIRECT=http://localhost:9999/callback
LAB="python ferramentas/oidc_lab.py"

curl -s http://broker.localhost:8080/realms/portal/.well-known/openid-configuration
curl -s $BROKER/certs
curl -s http://idp.localhost:8081/realms/univali/protocol/openid-connect/certs

eval "$($LAB pkce)"
echo "$BROKER/auth?client_id=$CLIENTE&response_type=code&scope=openid%20profile%20email&redirect_uri=$REDIRECT&state=xyz123&code_challenge=$CHALLENGE&code_challenge_method=S256"
CODE='<CODE_DA_BARRA_DE_ENDERECO>'
curl -s -u "$CLIENTE:$SEGREDO" -d grant_type=authorization_code -d "code=$CODE" \
     -d "redirect_uri=$REDIRECT" -d "code_verifier=$VERIFIER" $BROKER/token > tokens.json
AT=$($LAB campo access_token < tokens.json)
RT=$($LAB campo refresh_token < tokens.json)
IDT=$($LAB campo id_token < tokens.json)
$LAB decodificar "$AT"
$LAB decodificar "$IDT"

eval "$($LAB pkce)"
curl -s -u "$CLIENTE:$SEGREDO" -d scope=openid -d "code_challenge=$CHALLENGE" \
     -d code_challenge_method=S256 $BROKER/auth/device > device.json
cat device.json
DEVICE_CODE=$($LAB campo device_code < device.json)
curl -s -u "$CLIENTE:$SEGREDO" -d grant_type=urn:ietf:params:oauth:grant-type:device_code \
     -d "device_code=$DEVICE_CODE" -d "code_verifier=$VERIFIER" $BROKER/token

curl -s -H "Authorization: Bearer $AT" $BROKER/userinfo
curl -s -u "$API:$SEGREDO_API" -d "token=$AT" $BROKER/token/introspect
curl -s -u "$CLIENTE:$SEGREDO" -d grant_type=refresh_token -d "refresh_token=$RT" $BROKER/token
