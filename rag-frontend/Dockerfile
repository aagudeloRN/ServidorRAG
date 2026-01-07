FROM node:18-alpine

WORKDIR /app

# Instalar dependencias
COPY package*.json ./
RUN npm install

# Copiar código fuente
COPY . .

# Exponer puerto de Vite default
EXPOSE 5173

# Correr en modo desarrollo exposando el host
CMD ["npm", "run", "dev", "--", "--host"]
