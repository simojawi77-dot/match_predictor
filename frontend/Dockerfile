FROM node:20-alpine

WORKDIR /app

COPY package.json ./
RUN npm install

COPY . .

# Used when Next.js generates the server-side /api reverse proxy.
ARG API_INTERNAL_URL=http://backend:8000
ENV API_INTERNAL_URL=${API_INTERNAL_URL}

RUN npm run build

EXPOSE 3000

CMD ["npm", "run", "start"]

