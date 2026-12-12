FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY index.html /usr/share/nginx/html/index.html
COPY docs/API.md /usr/share/nginx/html/docs/API.md
COPY README.md /usr/share/nginx/html/README.md
EXPOSE 80
