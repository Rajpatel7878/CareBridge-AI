FROM node:22-alpine

WORKDIR /app

# Install dependencies and build as the non-root node user.
COPY --chown=node:node package*.json ./
RUN chown -R node:node /app
USER node
RUN npm ci

# Copy application code
COPY --chown=node:node . .

# Build frontend
RUN npm run build

# Expose port
EXPOSE 5173

# Serve the production build
CMD ["npm", "run", "preview", "--", "--host", "0.0.0.0", "--port", "5173"]
