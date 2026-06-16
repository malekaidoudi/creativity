# ============================================
# Dockerfile for CabinetKinés API (NestJS)
# ============================================

# Stage 1: Build
FROM node:20-alpine AS builder

WORKDIR /app

# Install pnpm
RUN npm install -g pnpm

# Copy package files
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY application/api/package.json ./application/api/

# Install dependencies
RUN pnpm install --frozen-lockfile

# Copy source code
COPY application/api ./application/api

# Generate Prisma client
RUN pnpm --filter @cabinet-kines/api run prisma:generate

# Build the application
RUN pnpm --filter @cabinet-kines/api run build

# Stage 2: Production
FROM node:20-alpine AS production

WORKDIR /app

# Install pnpm
RUN npm install -g pnpm

# Copy package files
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY application/api/package.json ./application/api/

# Install production dependencies only
RUN pnpm install --frozen-lockfile --prod

# Copy built application
COPY --from=builder /app/application/api/dist ./application/api/dist
COPY --from=builder /app/application/api/prisma ./application/api/prisma
COPY --from=builder /app/node_modules/.pnpm/@prisma+client*/node_modules/@prisma/client ./node_modules/@prisma/client

# Generate Prisma client for production
RUN pnpm --filter @cabinet-kines/api run prisma:generate

# Expose port
EXPOSE 3000

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD wget --no-verbose --tries=1 --spider http://localhost:3000/api/health || exit 1

# Start the application
CMD ["node", "application/api/dist/main.js"]
