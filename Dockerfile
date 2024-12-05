FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
RUN pip install gunicorn eventlet
COPY . .
RUN mkdir -p var
RUN python init_db.py
EXPOSE 5000
CMD ["gunicorn", \
     "--bind", "0.0.0.0:5000", \
     "--worker-class", "eventlet", \
     "--workers", "4", \
     "--threads", "2", \
     "--worker-connections", "1000", \
     "--timeout", "120", \
     "app:app"]