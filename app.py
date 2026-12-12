import os
import re
from urllib.parse import urljoin
from flask import Flask, Response, jsonify
import requests
from bs4 import BeautifulSoup

app = Flask(__name__)

LOGIN_URL = "https://sip.registercamp.com/"
DASHBOARD_URL = "https://sip.registercamp.com/cp/icc/"


def xml_response(balance_string: str, error: int = 0) -> Response:
    safe_balance = (
        balance_string.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        "<response>\n"
        f"  <error>{error}</error>\n"
        f"  <balanceString>{safe_balance}</balanceString>\n"
        "</response>"
    )
    return Response(xml, mimetype="application/xml; charset=utf-8")


def fetch_hostserver_balance():
    user = os.getenv("VOIP_USER", "").strip()
    password = os.getenv("VOIP_PASS", "").strip()

    if not user or not password:
        return "Login Not Configured", 1

    session = requests.Session()
    session.headers.update({
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    })

    try:
        r_login = session.get(LOGIN_URL, timeout=20)
        r_login.raise_for_status()

        soup = BeautifulSoup(r_login.text, "html.parser")
        form = soup.find("form")
        post_url = LOGIN_URL
        payload = {}

        if form:
            action = (form.get("action") or "").strip()
            if action and action != "#":
                post_url = urljoin(LOGIN_URL, action)

            for inp in form.find_all("input"):
                name = inp.get("name")
                if not name:
                    continue
                inp_type = (inp.get("type") or "text").lower()
                val = inp.get("value") or ""

                if inp_type == "password":
                    payload[name] = password
                elif inp_type == "hidden":
                    payload[name] = val
                elif not val and re.search(
                    r"(user|login|phone|mobile|sip|email|account)", name, re.I
                ):
                    payload[name] = user
                else:
                    payload[name] = val

        if not any(re.search(r"(user|login|phone|mobile|sip|email|account)", k, re.I) for k in payload):
            payload["username"] = user
        if not any(re.search(r"pass", k, re.I) for k in payload):
            payload["password"] = password

        session.post(post_url, data=payload, headers={"Referer": LOGIN_URL}, timeout=20)

        r_dash = session.get(DASHBOARD_URL, headers={"Referer": post_url}, timeout=20)
        r_dash.raise_for_status()

        dash_soup = BeautifulSoup(r_dash.text, "html.parser")
        full_text = re.sub(r"\s+", " ", dash_soup.get_text(" ", strip=True))

        match = re.search(r"Client Balance\s*([0-9]+(?:\.[0-9]+)?)", full_text, re.I)
        if match:
            return f"৳{match.group(1)}", 0

        return "Session Expired", 1

    except requests.RequestException:
        return "Connection Failed", 1


@app.route("/")
def home():
    return jsonify({"status": "ok", "service": "hostserver-balance"})


@app.route("/balance")
def balance():
    bal_str, err = fetch_hostserver_balance()
    return xml_response(bal_str, err)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
