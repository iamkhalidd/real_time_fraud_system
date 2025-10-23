# webhook_server.py
from flask import Flask, request, jsonify
import threading
import queue

app = Flask(__name__)
# We'll set queue externally by assigning webhook_q in the importing module
webhook_q = None

@app.route('/webhook', methods=['POST'])
def webhook():
    global webhook_q
    data = request.get_json(force=True)
    if webhook_q is None:
        return jsonify({'status': 'queue_not_ready'}), 500
    webhook_q.put(data)
    return jsonify({'status': 'received'}), 200

def run_server(q, host='0.0.0.0', port=5000):
    global webhook_q
    webhook_q = q
    # Run Flask in threaded mode so it doesn't block
    app.run(host=host, port=port, threaded=True)
