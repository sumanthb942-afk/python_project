# Compatibility entry point for users who prefer: python app.py
from bms import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
