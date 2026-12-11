import os
import re
from flask import Flask, Response
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

app = Flask(__name__)

# ড্যাশবোর্ড লিংক (দুই অংশে দেওয়া হয়েছে যাতে অটো-ফরম্যাটিংয়ে না ভাঙে)
DOMAIN = "https://registercamp.com"
DASHBOARD_URL = "https://" + DOMAIN + "/cp/icc/"

# Render-এর Environment Variables থেকে কুকি নেবে
COOKIE_VAL = os.environ.get("VSM_COOKIE", "").strip()

@app.route('/')
def get_vsm_balance():
    if not COOKIE_VAL:
        xml_err = '<?xml version="1.0" encoding="utf-8"?><response><error>1</error><balanceString>Cookie Missing</balanceString></response>'
        return Response(xml_err, mimetype='text/xml')

    # যদি শুধু মান দেওয়া থাকে তবে সামনে vsmapp= যোগ করে নেবে
    cookie_header = COOKIE_VAL if "vsmapp=" in COOKIE_VAL else f"vsmapp={COOKIE_VAL}"

    headers = {
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Cookie": cookie_header,
        "Referer": "https://" + DOMAIN + "/",
        "User-Agent": "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Mobile Safari/537.36"
    }

    try:
        res = requests.get(DASHBOARD_URL, headers=headers, timeout=15, verify=False, allow_redirects=True)
        html_text = res.text

        # যদি লগআউট হয়ে লগইন পেজে চলে যায়
        if "Log in to your account" in html_text or "Enter password" in html_text:
            xml_err = '<?xml version="1.0" encoding="utf-8"?><response><error>1</error><balanceString>Session Expired</balanceString></response>'
            return Response(xml_err, mimetype='text/xml')

        # HTML পেজ থেকে "Client Balance" এর পরের টাকা (যেমন 17.85 BDT) খুঁজে বের করা
        match = re.search(r'Client Balance.*?([\d,]+\.\d+)\s*BDT', html_text, re.DOTALL | re.IGNORECASE)
        if not match:
            # বিকল্পভাবে পেজে থাকা প্রথম BDT ব্যালেন্স খোঁজা
            match = re.search(r'([\d,]+\.\d+)\s*BDT', html_text)

        if match:
            balance_str = f"{match.group(1)} BDT"
            xml_output = f'<?xml version="1.0" encoding="utf-8"?><response><error>0</error><balanceString>{balance_str}</balanceString></response>'
            return Response(xml_output, mimetype='text/xml')
        else:
            xml_err = '<?xml version="1.0" encoding="utf-8"?><response><error>1</error><balanceString>Balance Not Found</balanceString></response>'
            return Response(xml_err, mimetype='text/xml')

    except Exception as e:
        xml_err = '<?xml version="1.0" encoding="utf-8"?><response><error>1</error><balanceString>Error</balanceString></response>'
        return Response(xml_err, mimetype='text/xml')

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)
