# Frontend image: nginx serves the web page and passes API calls to the backend.
FROM nginx:stable-alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf

COPY index.html styles.css app.js /usr/share/nginx/html/
COPY vendor /usr/share/nginx/html/vendor
