# simulator.py
import requests, time, random, json

URL = 'http://127.0.0.1:5000/webhook'  # webhook endpoint

def make_txn(amount=None):
    if amount is None:
        amount = random.choice([500, 2000, 15000, 50000, 250000, 700000])
    payload = {
        'transaction_id': str(int(time.time()*1000)) + '-' + str(random.randint(100,999)),
        'transaction_type': random.choice(['transfer','withdrawal','deposit']),
        'amount': float(amount),
        'old_balance': float(random.choice([1000,5000,20000,100000,300000,900000])),
        'new_balance': float(random.choice([0,500,15000,80000,200000,400000])),
        'receiver_balance': float(random.choice([1000,20000,50000,200000,1000000,5000000])),
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
    }
    return payload

if __name__ == '__main__':
    print('Starting simulator - sending 30 test transactions to', URL)
    for i in range(30):
        payload = make_txn()
        try:
            r = requests.post(URL, json=payload, timeout=5)
            print(i+1, 'sent, status', r.status_code, r.text)
        except Exception as e:
            print('Error sending:', e)
        time.sleep(0.5)
    print('Simulator finished.')
