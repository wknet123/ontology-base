ARG PYTHON_IMAGE=python:3.12-slim
FROM ${PYTHON_IMAGE}
ARG PIP_INDEX_URL=https://pypi.org/simple
ENV PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_INDEX_URL=${PIP_INDEX_URL}
WORKDIR /app
COPY packages/metamodel /opt/metamodel
RUN pip install --no-cache-dir /opt/metamodel
COPY packages/model_gateway /opt/model_gateway
RUN pip install --no-cache-dir /opt/model_gateway
COPY apps/core-api/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY apps/core-api/app ./app
COPY evals ./evals
EXPOSE 3001
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "3001"]
