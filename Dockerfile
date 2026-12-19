FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY tranzi_mcp.py .
ENV TRANZI_API=https://tranzi.of-ab.eu HOST=0.0.0.0 PORT=8890
EXPOSE 8890
CMD ["python", "tranzi_mcp.py"]
