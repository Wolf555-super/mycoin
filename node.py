import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chain
import wallet

PORT = 8821


def status_dict():
    c = chain.load_chain() or chain.init_chain()
    addr = wallet.get_or_create_address()
    return {
        "name": chain.COIN_NAME,
        "symbol": chain.SYMBOL,
        "height": c[-1]["height"],
        "blocks": len(c),
        "difficulty": chain.DIFFICULTY,
        "address": addr,
        "balance": chain.balance_of(c, addr),
        "genesis": c[0]["hash"],
        "time": chain.now_iso(),
    }


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path in ("/", "/status"):
            body = json.dumps(status_dict(), ensure_ascii=False, indent=2)
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(body.encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, fmt, *args):
        pass


def main():
    addr = wallet.get_or_create_address()
    chain.init_chain()
    print("Узел %s запущен на http://127.0.1:%d/" % (chain.COIN_NAME, PORT))
    print("Адрес для майнинга: %s" % addr)
    print("Открой /status — высота и баланс растут по мере синка/майнинга.")
    HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()