FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
RUN pip install gunicorn

# Create startup script
RUN echo '#!/bin/python3\n\
import os\n\
os.sched_setscheduler(0, os.SCHED_RR, os.sched_param(1))\n\
from app import app' > /app/wsgi.py && \
chmod +x /app/wsgi.py

COPY . .
RUN mkdir -p var
RUN python init_db.py
EXPOSE 5000

ENV PYTHONPATH="/app:${PYTHONPATH}"

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--worker-class", "eventlet", "--preload", "wsgi:app"]