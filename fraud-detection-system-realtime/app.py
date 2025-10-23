# app.py - Streamlit dashboard that starts a local Flask webhook server in a background thread.
import streamlit as st
import joblib
import pandas as pd
import numpy as np
import threading, queue, os, time, csv
from datetime import datetime

# Start Flask webhook server in background
from webhook_server import run_server

st.set_page_config(page_title='Real-time Fraud Detection', layout='wide')

st.title('🇳🇬 Real-Time Fraud Detection & Prevention (₦)')
st.markdown('This app runs a local webhook server and a Streamlit dashboard. Use simulator.py to POST transactions to the webhook.')

# Paths
MODEL_PATH = os.path.join('models', 'fraud_model.pkl')
BLOCKED_CSV = os.path.join('data', 'blocked_report.csv')
LOG_CSV = os.path.join('data', 'transaction_log.csv')

# Load or train placeholder model if missing
@st.cache_resource
def load_or_warn_model():
    if os.path.exists(MODEL_PATH):
        return joblib.load(MODEL_PATH)
    else:
        st.warning('No trained model found at models/fraud_model.pkl. Run train_model.py first to create a model. The app will still process webhooks with rule-based logic.')
        return None

model = load_or_warn_model()

# Create queue and start webhook server thread once
if 'webhook_thread_started' not in st.session_state:
    st.session_state.webhook_q = queue.Queue()
    def flask_thread(q):
        run_server(q, host='127.0.0.1', port=5000)
    t = threading.Thread(target=flask_thread, args=(st.session_state.webhook_q,), daemon=True)
    t.start()
    st.session_state.webhook_thread_started = True
    st.success('Webhook server started at http://127.0.0.1:5000/webhook')

# Ensure CSV files exist
if not os.path.exists(BLOCKED_CSV):
    with open(BLOCKED_CSV, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['timestamp','transaction_id','transaction_type','amount','old_balance','new_balance','receiver_balance','ml_result','rule_flags'])

if not os.path.exists(LOG_CSV):
    with open(LOG_CSV, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['timestamp','transaction_id','transaction_type','amount','old_balance','new_balance','receiver_balance','ml_result','rule_flags'])

# Utility: append to CSV
def append_csv(path, row):
    with open(path, 'a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(row)

# Rule-based checks
def rule_checks(tx):
    issues = []
    amount = float(tx.get('amount',0))
    old_balance = float(tx.get('old_balance',0))
    new_balance = float(tx.get('new_balance',0))
    receiver_balance = float(tx.get('receiver_balance',0))
    tx_type = tx.get('transaction_type','transfer')

    if amount > 500000 and new_balance == 0:
        issues.append('High-value tx with zero new balance')
    if tx_type == 'transfer' and amount > old_balance:
        issues.append('Transfer exceeds sender balance')
    if old_balance < 1000 and amount > 10000:
        issues.append('Low balance account attempting large transfer')
    if receiver_balance > 5000000:
        issues.append('Receiver wallet unusually large - potential mule')

    return issues

# Process incoming transactions from queue
if 'processed_txns' not in st.session_state:
    st.session_state.processed_txns = []

# Poll queue and process
def poll_queue():
    q = st.session_state.webhook_q
    processed = 0
    while True:
        try:
            item = q.get_nowait()
        except Exception:
            break
        # Standardize fields
        tx = {
            'transaction_id': item.get('transaction_id', 'local-' + str(int(time.time()*1000))),
            'transaction_type': item.get('transaction_type', 'transfer'),
            'amount': float(item.get('amount', 0)),
            'old_balance': float(item.get('old_balance', 0)),
            'new_balance': float(item.get('new_balance', 0)),
            'receiver_balance': float(item.get('receiver_balance', 0)),
            'timestamp': item.get('timestamp', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
        }

        # ML prediction if model present
        ml_result = 'unknown'
        try:
            if model is not None:
                features = np.array([[tx['amount'], tx['old_balance'], tx['new_balance'], tx['receiver_balance']]])
                pred = model.predict(features)[0]
                ml_result = 'fraud' if int(pred) == 1 else 'legit'
            else:
                ml_result = 'unknown'
        except Exception as e:
            ml_result = 'error'

        # Rule checks
        flags = rule_checks(tx)

        blocked = False
        # Block if ML predicts fraud or rule flags present
        if ml_result == 'fraud' or len(flags) > 0:
            blocked = True

        # Log to CSVs
        row = [tx['timestamp'], tx['transaction_id'], tx['transaction_type'], tx['amount'], tx['old_balance'], tx['new_balance'], tx['receiver_balance'], ml_result, ';'.join(flags)]
        append_csv(LOG_CSV, row)
        if blocked:
            append_csv(BLOCKED_CSV, row)

        tx['ml_result'] = ml_result
        tx['rule_flags'] = flags
        tx['blocked'] = blocked
        st.session_state.processed_txns.insert(0, tx)
        processed += 1
    return processed

# UI - controls and live stream
st.sidebar.header('Controls')
st.sidebar.markdown('Webhook listening on **127.0.0.1:5000/webhook**')
refresh_seconds = st.sidebar.number_input('Refresh interval (secs)', min_value=1, max_value=10, value=2)

st.header('Live Transaction Stream')
cols = st.columns([2,1])
with cols[0]:
    container = st.container()
    processed = poll_queue()
    if processed > 0:
        st.success(f'Processed {processed} new transactions.')
    else:
        st.info('No new transactions received yet. Use simulator.py to send sample transactions.')

    # Show latest 20 processed
    df_show = pd.DataFrame(st.session_state.processed_txns[:50])
    if not df_show.empty:
        # format amounts with ₦
        df_show = df_show.copy()
        for col in ['amount','old_balance','new_balance','receiver_balance']:
            if col in df_show.columns:
                df_show[col] = df_show[col].apply(lambda x: f'₦{x:,.2f}')
        st.dataframe(df_show, use_container_width=True)
with cols[1]:
    # Metrics
    total = len(st.session_state.processed_txns)
    blocked = sum(1 for x in st.session_state.processed_txns if x.get('blocked'))
    blocked_rate = (blocked / total * 100) if total > 0 else 0.0
    st.metric('Total processed', total)
    st.metric('Blocked', blocked)
    st.metric('Blocked rate', f'{blocked_rate:.2f}%')

    st.markdown('**Download reports**')
    if os.path.exists(BLOCKED_CSV):
        with open(BLOCKED_CSV, 'rb') as f:
            st.download_button('Download blocked_report.csv', f, file_name='blocked_report.csv')
    if os.path.exists(LOG_CSV):
        with open(LOG_CSV, 'rb') as f:
            st.download_button('Download transaction_log.csv', f, file_name='transaction_log.csv')

# Manual test area
st.header('Manual Transaction Test (real-time)')
with st.form('manual_txn'):
    t_type = st.selectbox('Type', ['transfer','withdrawal','deposit'])
    amt = st.number_input('Amount (₦)', min_value=0.0, value=1000.0, step=100.0)
    old_bal = st.number_input('Old balance (₦)', min_value=0.0, value=5000.0, step=100.0)
    new_bal = st.number_input('New balance (₦)', min_value=0.0, value=4000.0, step=100.0)
    recv_bal = st.number_input("Receiver balance (₦)", min_value=0.0, value=20000.0, step=100.0)
    submitted = st.form_submit_button('Send transaction to processor')
    if submitted:
        payload = {
            'transaction_id': 'manual-' + str(int(time.time()*1000)),
            'transaction_type': t_type,
            'amount': float(amt),
            'old_balance': float(old_bal),
            'new_balance': float(new_bal),
            'receiver_balance': float(recv_bal),
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        st.session_state.webhook_q.put(payload)
        st.success('Transaction sent to processor.')

st.markdown('---')
st.caption('Built by Khalid — Real-time fraud detection & prevention demo (local).')
# Auto-refresh
time.sleep(refresh_seconds)
st.experimental_rerun()
