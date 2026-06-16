# ============================================
# Dockerfile for CabinetKinés Web (React/Vite)
# ============================================

# Stage 1: Build
FROM node:20-alpine AS builder

WORKDIR /app

# Install pnpm
RUN npm install -g pnpm

# Copy package files
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY application/web/package.json ./application/web/

# Install dependencies
RUN pnpm install --frozen-lockfile

# Copy source code
COPY application/web ./application/web

# Build argument for API URL
ARG VITE_API_URL=http://localhost:3000/api

# Build the application
ENV VITE_API_URL=$VITE_API_URL
RUN pnpm --filter @cabinet-kines/web run build

# Stage 2: Serve with nginx
FROM nginx:alpine AS production

# Copy nginx configuration
COPY application/web/nginx.conf /etc/nginx/conf.d/default.conf

# Copy built assets
COPY --from=builder /app/application/web/dist /usr/share/nginx/html

# Expose port
EXPOSE 80

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD wget --no-verbose --tries=1 --spider http://localhost:80 || exit 1

CMD ["nginx", "-g", "daemon off;"]
