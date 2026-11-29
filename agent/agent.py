import os
import socket
import time

import psutil
import requests

API_URL = os.getenv('API_URL','http://backend:8000')
API_KEY = os.getenv('API_KEY', 'change-me')
HOST_NAME = os.getenv('HOST_NAME', socket.gethostname())
INTERVAL = int(os.getenv('INTERVAL', '10'))

def collect():
    return {
        'host': HOST_NAME,
        'cpu': psutil.cpu_percent(interval=1),
        'ram': psutil.virtual_memory().percent,
        'disk': psutil.disk_usage('/').percent,
    }

def main():
    print(
        f'Agent {HOST_NAME} sending to {API_URL} every {INTERVAL}s',
        flush=True
    )

    while True:
        try:
            r = requests.post(
                f'{API_URL}/ingest',
                json=collect(),
                headers={'X-API-KEY': API_KEY},
                timeout=5,
            )
            print('sent, status', r.status_code, flush=True)
        except requests.RequestException as e:
            print('send failed,will retry:', e,flush=True)
        time.sleep(INTERVAL)

if __name__ =='__main__':
    main()