FROM node:22-alpine
WORKDIR /app
COPY package.json ./
COPY mcp-server ./mcp-server
USER node
ENTRYPOINT ["node", "mcp-server/index.mjs"]
