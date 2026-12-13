# Этап 1: сборка клиентской части (TypeScript + React -> статические файлы)
FROM node:20-alpine AS build
WORKDIR /app
COPY package.json ./
RUN npm install --no-audit --no-fund
COPY . .
RUN npm run build

# Этап 2: веб-сервер nginx раздает статические файлы и проксирует /api/ на backend
FROM nginx:1.27-alpine
RUN apk add --no-cache openssl
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY certs.sh /docker-entrypoint.d/05-certs.sh
RUN chmod +x /docker-entrypoint.d/05-certs.sh
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80 443
