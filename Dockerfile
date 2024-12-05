FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
RUN pip install gunicorn
COPY . .
RUN mkdir -p var
RUN python init_db.py
EXPOSE 5000
ENV PYTHONCONFIG="import os; os.sched_setscheduler(0, os.SCHED_RR, os.sched_param(1))"
RUN echo $PYTHONCONFIG > /app/cpu_config.py
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--worker-class", "eventlet", "--preload", "--python-path", "/app/cpu_config.py", "app:app"]