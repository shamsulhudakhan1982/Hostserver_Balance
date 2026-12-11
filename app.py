import os
import re
from flask import Flask, Response
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

app = Flask(__name__)

# লিংক যাতে অটো-ফরম্যাটিংয়ে না ভাঙে তাই দুই অংশে দেওয়া হলো
SUB = "sip."
HOST = "registercamp.com"
DASHBOARD_URL = "https://" + SUB + HOST + "/cp/icc/"

COOKIE_VAL = os.environ.get("VSM_COOKIE", "").strip()

@app.route('/')
def get_vsm_balance():
    if not COOKIE_VAL:
        xml_err = '<?xml version="1.0" encoding="utf-8"?><response><error>1</error><balanceString>Cookie Missing</balanceString></response>'
        return Response(xml_err, mimetype='text/xml')

    cookie_header = COOKIE_VAL if "vsmapp=" in COOKIE_VAL else f"vsmapp={COOKIE_VAL}"

    headers = {
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Cookie": cookie_header,
        "Referer": "https://" + SUB + HOST + "/",
        "User-Agent": "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Mobile Safari/537.36"
    }

    try:
        res = requests.get(DASHBOARD_URL, headers=headers, timeout=15, verify=False, allow_redirects=True)
        html_text = res.text

        if "Log in to your account" in html_text or "Enter password" in html_text:
            xml_err = '<?xml version="1.0" encoding="utf-8"?><response><error>1</error><balanceString>Session Expired</balanceString></response>'
            return Response(xml_err, mimetype='text/xml')

        match = re.search(r'Client Balance.*?([\d,]+\.\d+)\s*BDT', html_text, re.DOTALL | re.IGNORECASE)
        if not match:
            match = re.search(r'([\d,]+\.\d+)\s*BDT', html_text)

        if match:
            balance_str = f"{match.group(1)} BDT"
            xml_output = f'<?xml version="1.0" encoding="utf-8"?><response><error>0</error><balanceString>{balance_str}</balanceString></response>'
            return Response(xml_output, mimetype='text/xml')
        else:
            xml_err = '<?xml version="1.0" encoding="utf-8"?><response><error>1</error><balanceString>Balance Not Found</balanceString></response>'
            return Response(xml_err, mimetype='text/xml')

    except Exception as e:
        xml_err = f'<?xml version="1.0" encoding="utf-8"?><response><error>1</error><balanceString>Err: {str(e)[:40]}</balanceString></response>'
        return Response(xml_err, mimetype='text/xml')

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)
