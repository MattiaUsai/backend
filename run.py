"""
Entry point dell'applicazione
"""
from app import create_app

app = create_app('development')

if __name__ == '__main__':
    print(f"JWT_SECRET_KEY: {app.config.get('JWT_SECRET_KEY')[:30]}...")
    # use_reloader=False evita il doppio caricamento
    app.run(host='0.0.0.0', port=5000, debug=True, use_reloader=False)