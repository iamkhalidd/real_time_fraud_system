# Real-Time Fraud Detection & Prevention (Local Demo)

## What this package contains
- `train_model.py` : Trains a simple RandomForest model and saves it to `models/fraud_model.pkl`.
- `app.py` : Streamlit dashboard that starts a local Flask webhook server (127.0.0.1:5000/webhook), processes incoming transactions in real-time, applies ML + rule-based checks, blocks suspicious transactions, and logs them to CSV.
- `webhook_server.py` : Minimal Flask app used by `app.py` to receive POST webhooks.
- `simulator.py` : Simple script that posts sample transactions to the webhook for testing real-time processing.
- `requirements.txt` : Python package requirements.
- `data/blocked_report.csv` and `data/transaction_log.csv` : Generated when the app runs and transactions are processed.

## How to run (Windows / PyCharm)
1. Create and activate your virtual environment in PyCharm or terminal:
   ```bash
   python -m venv .venv
   .\\.venv\\Scripts\\activate   # Windows
   source .venv/bin/activate     # macOS / Linux
   ```

2. Install requirements:
   ```bash
   pip install -r requirements.txt
   ```

3. Train the model (creates `models/fraud_model.pkl`):
   ```bash
   python train_model.py
   ```

4. Run the Streamlit dashboard (it starts the webhook server automatically):
   ```bash
   streamlit run app.py
   ```

5. (Optional) In another terminal, run the simulator to send sample transactions:
   ```bash
   python simulator.py
   ```

## How it works
- `app.py` creates an in-memory `queue.Queue()` and starts the Flask webhook server in a background thread. Incoming webhook POSTs are placed on the queue.
- The Streamlit loop polls the queue, processes transactions using the ML model and rule checks, and logs results to CSVs. Suspicious transactions are appended to `data/blocked_report.csv`.
- The UI shows a live stream of processed transactions, provides metrics and allows downloading logs.

## Next steps (production-grade suggestions)
- Replace the sample model with a model trained on real transactional data (safely anonymized).
- Use a message broker (Redis, RabbitMQ, Kafka) for high-throughput streaming in production.
- Add authentication, secure webhook endpoints, and rate limits.
- Integrate automated alerting (email/SMS) or direct API calls to your payment gateway to block transactions.

## Author
Built by Khalid — Real-time fraud detection & prevention demo (local).
