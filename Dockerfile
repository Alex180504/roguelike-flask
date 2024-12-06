FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
RUN pip install gunicorn
COPY . .
RUN mkdir -p var/logs
RUN chmod -R 777 var
RUN python init_db.py
EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--worker-class", "eventlet", "app:app", "--log-file", "var/logs/gunicorn.log", "--log-level", "info"]