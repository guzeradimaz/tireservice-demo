# Static site, bot emulator and КП (public/) behind nginx. The bot has its own bot/Dockerfile.
FROM nginx:1.27-alpine
COPY public/ /usr/share/nginx/html/
EXPOSE 80
