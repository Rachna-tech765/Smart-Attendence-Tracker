FROM python:3.9-slim
WORKDIR /app
COPY . .
RUN pip install flask flask-sqlalchemy flask-login
# Database initialize on build
RUN python -c "from app import db, app; with app.app_context(): db.create_all()"
EXPOSE 5000
CMD ["python", "app.py"]