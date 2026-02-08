Run backend locally:

1. Create and activate a Python virtualenv (recommended):
   python -m venv venv
   venv\Scripts\activate   (Windows) or source venv/bin/activate (mac/linux)

2. Install dependencies:
   pip install -r requirements.txt

3. Start the server:
   python app.py

4. Open the frontend:
   http://127.0.0.1:5000/service.html  (or http://127.0.0.1:5000/)

Notes:
- The SQLite DB file `service_connect.db` is created automatically in the project root and persists provider/client records.
- The frontend must call the API endpoints (the supplied service.html already does). If you run the server on a different host/port, update fetch URLs in the frontend.
