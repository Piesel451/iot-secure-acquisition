#!/bin/sh
set -e
cd /certs
mkdir -p ca mqtt modbus rest
chown 1000:1000 ca mqtt modbus rest
#ca
step certificate create "IoT Lab CA" ca/ca.crt ca/ca.key \
  --profile root-ca --no-password --insecure

chown 1000:1000 ca/ca.crt ca/ca.key 
chmod 644 ca/ca.crt
chmod 600 ca/ca.key


#mqtt broker
step certificate create "mosquitto" mqtt/server.crt mqtt/server.key \
  --ca ca/ca.crt --ca-key ca/ca.key \
  --san mosquitto --san localhost --san 127.0.0.1 \
  --not-after 8760h \
  --no-password --insecure

chown 1883:1883 mqtt/server.key mqtt/server.crt #uzytkownik mosquitto
chmod 644 mqtt/server.crt
chmod 600 mqtt/server.key


#mqtt client
step certificate create "mqtt-client" mqtt/client.crt mqtt/client.key \
  --ca ca/ca.crt --ca-key ca/ca.key \
  --not-after 8760h \
  --no-password --insecure

chown 1000:1000 mqtt/client.key mqtt/client.crt
chmod 644 mqtt/client.crt
chmod 600 mqtt/client.key

echo "MQTT mTLS certificates ready"

#modbus server
step certificate create "pymodbus-server" modbus/server.crt modbus/server.key \
  --ca ca/ca.crt --ca-key ca/ca.key \
  --san modbus-server --san localhost --san 127.0.0.1 \
  --not-after 8760h \
  --no-password --insecure

chown 1000:1000 modbus/server.key modbus/server.crt #uzytkownik startowy
chmod 644 modbus/server.crt
chmod 600 modbus/server.key

#modbus client
step certificate create "pymodbus-client" modbus/client.crt modbus/client.key \
  --ca ca/ca.crt --ca-key ca/ca.key \
  --not-after 8760h \
  --no-password --insecure

chown 1000:1000 modbus/client.key modbus/client.crt #uzytkownik startowy
chmod 644 modbus/client.crt
chmod 600 modbus/client.key

echo "MODBUS mTLS certificates ready"

#rest api
step certificate create "rest-api" rest/server.crt rest/server.key \
  --ca ca/ca.crt --ca-key ca/ca.key \
  --san rest-api --san localhost --san 127.0.0.1 \
  --not-after 8760h \
  --no-password --insecure\

chown 1000:1000 rest/server.key rest/server.crt
chmod 644 rest/server.crt
chmod 600 rest/server.key

echo "REST HTTPS certificate and API key ready"

