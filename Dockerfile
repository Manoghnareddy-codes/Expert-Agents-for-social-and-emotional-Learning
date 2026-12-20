FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN python -m sel_agent.build_graph
EXPOSE 8000
CMD ["uvicorn", "sel_agent.api:api", "--host", "0.0.0.0", "--port", "8000"]
