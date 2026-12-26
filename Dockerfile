FROM node:22-alpine AS ui
WORKDIR /ui
COPY package.json main.tsx index.html style.css ./
RUN npm install && npm run build
FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py ./
COPY --from=ui /ui/dist ./dist
USER 10001
CMD ["uvicorn","api:app","--host","0.0.0.0","--port","8000"]
