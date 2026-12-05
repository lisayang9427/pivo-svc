FROM alpine:3.20

RUN apk add --no-cache python3 curl unzip ca-certificates \
 && curl -fsSL -o /tmp/xray.zip https://github.com/XTLS/Xray-core/releases/download/v25.10.15/Xray-linux-64.zip \
 && unzip -o /tmp/xray.zip -d /usr/local/bin xray \
 && chmod +x /usr/local/bin/xray \
 && rm /tmp/xray.zip

WORKDIR /srv
COPY mux.py entrypoint.sh /srv/
EXPOSE 8080
CMD ["sh", "/srv/entrypoint.sh"]
