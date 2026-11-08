#!/bin/sh
set -e
cd /certs

openssl req -x509 -newkey rsa:3072 -sha256 -days 365 -nodes \
  -keyout ca.key -out ca.crt -subj "/CN=IoT Lab CA"

openssl req -new -newkey rsa:3072 -nodes \
  -keyout server.key -out server.csr -subj "/CN=mosquitto"

printf 'subjectAltName=DNS:mosquitto,DNS:localhost,IP:127.0.0.1\nextendedKeyUsage=serverAuth\n' > server.ext

openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key \
  -CAcreateserial -out server.crt -days 365 -sha256 -extfile server.ext

chown 1883:1883 server.key
chmod 600 server.key

echo "Certs ganerated !"