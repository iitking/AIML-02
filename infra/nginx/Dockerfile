# FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE
# Nginx reverse-proxy Docker image
FROM nginx:1.25-alpine

# Remove the default config and copy our custom one
RUN rm /etc/nginx/conf.d/default.conf
COPY nginx.conf /etc/nginx/nginx.conf

EXPOSE 80 443
