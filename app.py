from flask import Flask, render_template
import os
import db
import auth
import trips

def create_app():
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY="dev", #for local dev only
        DATABASE=os.path.join(app.instance_path, 'rides.db')
    )
    os.makedirs(app.instance_path, exist_ok=True)
    @app.get("/health")
    def health():
        return {"status": "ok"}
    db.init_app(app)
    app.register_blueprint(auth.bp)
    app.register_blueprint(trips.bp) 
    @app.get("/")
    def index():
        return render_template('index.html')
    return app

app = create_app()