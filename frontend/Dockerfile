# --- build stage -----------------------------------------------------------
FROM node:20-slim AS build

WORKDIR /app
COPY package.json ./
RUN npm install

COPY . .
# VITE_API_BASE is baked into the static build at build time (Vite env
# vars are compile-time, not runtime) -- override via --build-arg if the
# backend isn't at the default http://localhost:8000.
ARG VITE_API_BASE=http://localhost:8000
ENV VITE_API_BASE=$VITE_API_BASE
RUN npm run build

# --- serve stage -------------------------------------------------------------
FROM nginx:alpine

COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 8080
