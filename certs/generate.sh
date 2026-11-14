#!/bin/sh
set -e
cd /certs

mkdir -p ca mqtt modbus

openssl req -x509 -newkey rsa:3072 -sha256 -days 365 -nodes \
  -keyout ca/ca.key -out ca/ca.crt -subj "/CN=IoT Lab CA" \
  -addext "basicConstraints=critical,CA:TRUE" \
  -addext "keyUsage=critical,keyCertSign,cRLSign"
chmod 600 ca/ca.key


#mqtt
openssl req -new -newkey rsa:3072 -nodes \
  -keyout mqtt/server.key -out mqtt/server.csr -subj "/CN=mosquitto"

printf 'subjectAltName=DNS:mosquitto,DNS:localhost,IP:127.0.0.1\nextendedKeyUsage=serverAuth\n' > mqtt/server.ext

openssl x509 -req -in mqtt/server.csr -CA ca/ca.crt -CAkey ca/ca.key \
  -CAserial ca/ca.srl -CAcreateserial -out mqtt/server.crt \
  -days 365 -sha256 -extfile mqtt/server.ext

chown 1883:1883 mqtt/server.key
chmod 600 mqtt/server.key
echo "MQTT TLS certificates ready"

#modbus
openssl req -new -newkey rsa:3072 -nodes \
  -keyout modbus/server.key -out modbus/server.csr -subj "/CN=pymodbus"

printf 'subjectAltName=DNS:modbus-server,DNS:localhost,IP:127.0.0.1\nextendedKeyUsage=serverAuth\n' > modbus/server.ext

openssl x509 -req -in modbus/server.csr -CA ca/ca.crt -CAkey ca/ca.key \
  -CAserial ca/ca.srl -CAcreateserial -out modbus/server.crt \
  -days 365 -sha256 -extfile modbus/server.ext

chown 1000:1000 modbus/server.key
chmod 600 modbus/server.key
echo "MODBUS TLS certificates ready"

