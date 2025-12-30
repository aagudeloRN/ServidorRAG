#!/bin/bash
# Script para instalar dependencias del frontend

cd /home/aagudelo/Test/ServidorRAG/rag-frontend

echo "Instalando react-dropzone..."
npm install react-dropzone

echo ""
echo "✅ Dependencias instaladas"
echo ""
echo "Ahora reinicia el servidor de desarrollo:"
echo "  Ctrl+C para detener el servidor actual"
echo "  npm run dev para reiniciarlo"
