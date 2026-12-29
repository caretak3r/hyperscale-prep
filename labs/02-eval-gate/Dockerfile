FROM python:3.13-slim
WORKDIR /app
COPY dataset.py exercises.py reference_solution.py pipeline.py server.py traffic.py /app/
RUN chmod -R a+rX /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
USER 10001:10001
EXPOSE 8080
CMD ["python", "server.py"]
