#!/bin/sh
# Создание самоподписанного сертификата для HTTPS при первом запуске контейнера,
# если сертификат организации не подключен в каталог /etc/nginx/certs.
set -e
mkdir -p /etc/nginx/certs
if [ ! -f /etc/nginx/certs/server.crt ]; then
  openssl req -x509 -nodes -newkey rsa:2048 -days 365 \
    -subj "/CN=localhost" \
    -keyout /etc/nginx/certs/server.key -out /etc/nginx/certs/server.crt
  echo "Создан самоподписанный сертификат HTTPS"
fi
